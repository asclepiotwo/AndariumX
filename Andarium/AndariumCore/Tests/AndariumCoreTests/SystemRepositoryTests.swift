// SPDX-License-Identifier: GPL-2.0-or-later

import Foundation
import Testing

@testable import AndariumCore

struct SystemRepositoryTests {
    private func temporaryDirectory() throws -> URL {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("andariumx-sysrepo-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        return url
    }

    private func makeSystemSource(
        in parent: URL,
        name: String,
        systemID: SystemID = .pixelEdition,
        version: String = "0.2.0",
        diskBytes: Data = Data("synthetic-system-disk-payload".utf8),
        abiList: [String] = ["arm64-v8a"],
        kernelFamily: String = "android-6.18",
        aotPolicy: SystemAOTPolicy = .disabledForDerivedImage,
        declaredDiskSizeOverride: Int? = nil
    ) throws -> (directory: URL, manifestData: Data, manifest: SystemManifest) {
        let dir = parent.appendingPathComponent(name, isDirectory: true)
        try FileManager.default.createDirectory(
            at: dir.appendingPathComponent("boot", isDirectory: true), withIntermediateDirectories: true)
        try FileManager.default.createDirectory(
            at: dir.appendingPathComponent("guest", isDirectory: true), withIntermediateDirectories: true)

        try Data("{}".utf8).write(to: dir.appendingPathComponent("release-manifest.json"))
        try Data("init=/init".utf8).write(to: dir.appendingPathComponent("boot/kernel-command-line.txt"))

        let declaredSize = declaredDiskSizeOverride ?? diskBytes.count
        let layoutJSON = """
            {"schema_version":2,"system_disk":{"size_bytes":\(declaredSize)}}
            """
        let layoutData = Data(layoutJSON.utf8)
        try layoutData.write(to: dir.appendingPathComponent("guest/partition-layout.json"))
        try diskBytes.write(to: dir.appendingPathComponent("guest/system.img"))

        let manifest = SystemManifest(
            systemID: systemID,
            version: version,
            baseReleaseID: "20261214-los24-r39",
            imageSHA256: SystemRepository.sha256Hex(data: diskBytes),
            partitionLayoutSHA256: SystemRepository.sha256Hex(data: layoutData),
            abiList: abiList,
            kernelFamily: kernelFamily,
            aotPolicy: aotPolicy,
            createdAt: Date(timeIntervalSince1970: 1_700_000_000)
        )
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        let manifestData = try encoder.encode(manifest)
        return (dir, manifestData, manifest)
    }

    @Test func stageVerifyActivateRollbackAndAOTPolicyWorkEndToEnd() throws {
        let root = try temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: root) }

        let bundle = root.appendingPathComponent("Bundle", isDirectory: true)
        let bundledSystem = bundle.appendingPathComponent(SystemCatalog.bundledSystemFolderName, isDirectory: true)
        try FileManager.default.createDirectory(at: bundledSystem, withIntermediateDirectories: true)
        let repoRoot = root.appendingPathComponent("Systems", isDirectory: true)
        let repo = SystemRepository(root: repoRoot)

        // Stage v0.2.0 derived image (disables AOT cleanly).
        let v1 = try makeSystemSource(
            in: root, name: "src-v1", version: "0.2.0",
            diskBytes: Data("derived-v1-bytes".utf8), aotPolicy: .disabledForDerivedImage)
        let activated1 = try repo.stageAndActivate(
            systemID: .pixelEdition, manifestData: v1.manifestData, sourceDirectory: v1.directory)
        #expect(activated1.version == "0.2.0")

        let catalog1 = SystemCatalog(bundleResourceURL: bundle, importedSystemsRoot: repoRoot)
        let resolved1 = try catalog1.resolveBoot(profileSystem: .pixelEdition, targetSystem: .pixelEdition)
        #expect(resolved1.source == .external(activated1))
        #expect(resolved1.aotPolicy == .disabledForDerivedImage)
        #expect(resolved1.aotDisabled == true)

        // Andarium Original stays strictly on bundled image with AOT preserved.
        let originalResolved = try catalog1.resolveBoot(
            profileSystem: .andariumOriginal, targetSystem: .andariumOriginal)
        #expect(originalResolved.source == .bundled)
        #expect(originalResolved.aotDisabled == false)

        // Stage v0.3.0 with preserveBundled policy and verify rotation to previous/.
        let v2 = try makeSystemSource(
            in: root, name: "src-v2", version: "0.3.0",
            diskBytes: Data("derived-v2-bytes".utf8), aotPolicy: .preserveBundled)
        _ = try repo.stageAndActivate(
            systemID: .pixelEdition, manifestData: v2.manifestData, sourceDirectory: v2.directory)
        if case let .valid(currentManifest, _) = repo.verify(systemID: .pixelEdition) {
            #expect(currentManifest.version == "0.3.0")
        } else {
            Issue.record("expected v0.3.0 to verify valid")
        }

        // Rollback restores v0.2.0.
        let outcome = try repo.rollback(systemID: .pixelEdition)
        if case let .restoredPrevious(restored, _) = outcome {
            #expect(restored.version == "0.2.0")
        } else {
            Issue.record("expected rollback to restore previous v0.2.0, got \(outcome)")
        }
        #expect(repo.lastRollbackRecord(for: .pixelEdition)?.action == "rollback")
    }

    @Test func rejectsCorruptTruncatedWrongSHAAndIncompatibleBundlesAndFallsBackSafely() throws {
        let root = try temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: root) }

        let bundle = root.appendingPathComponent("Bundle", isDirectory: true)
        let bundledSystem = bundle.appendingPathComponent(SystemCatalog.bundledSystemFolderName, isDirectory: true)
        try FileManager.default.createDirectory(at: bundledSystem, withIntermediateDirectories: true)
        let repoRoot = root.appendingPathComponent("Systems", isDirectory: true)
        let repo = SystemRepository(root: repoRoot)

        let good = try makeSystemSource(in: root, name: "src-good", version: "0.2.0")

        // Corrupt / truncated manifest JSON.
        #expect(throws: SystemRepositoryError.self) {
            try repo.stageAndActivate(
                systemID: .pixelEdition, manifestData: Data("{not-json".utf8), sourceDirectory: good.directory)
        }

        // Wrong systemID.
        let wrongID = try makeSystemSource(in: root, name: "src-wrong-id", systemID: .andariumOriginal)
        #expect(throws: SystemRepositoryError.systemIDMismatch(expected: .pixelEdition, actual: .andariumOriginal)) {
            try repo.stageAndActivate(
                systemID: .pixelEdition, manifestData: wrongID.manifestData, sourceDirectory: wrongID.directory)
        }

        // Incompatible ABI.
        let badABI = try makeSystemSource(in: root, name: "src-bad-abi", abiList: ["x86_64"])
        #expect(throws: SystemRepositoryError.incompatibleABI(["x86_64"])) {
            try repo.stageAndActivate(
                systemID: .pixelEdition, manifestData: badABI.manifestData, sourceDirectory: badABI.directory)
        }

        // Incompatible kernel family.
        let badKernel = try makeSystemSource(in: root, name: "src-bad-kernel", kernelFamily: "android-6.6")
        #expect(throws: SystemRepositoryError.incompatibleKernel("android-6.6")) {
            try repo.stageAndActivate(
                systemID: .pixelEdition, manifestData: badKernel.manifestData, sourceDirectory: badKernel.directory)
        }

        // Declared size mismatch.
        let badSize = try makeSystemSource(
            in: root, name: "src-bad-size", diskBytes: Data("abcdef".utf8), declaredDiskSizeOverride: 99)
        #expect(throws: SystemRepositoryError.sizeMismatch(file: "guest/system.img", declared: 99, actual: 6)) {
            try repo.stageAndActivate(
                systemID: .pixelEdition, manifestData: badSize.manifestData, sourceDirectory: badSize.directory)
        }

        // Activate good bundle, then corrupt system.img on disk to prove safe fallback to bundled system.
        _ = try repo.stageAndActivate(
            systemID: .pixelEdition, manifestData: good.manifestData, sourceDirectory: good.directory)
        let installedDisk = try #require(repo.currentDirectory(for: .pixelEdition))
            .appendingPathComponent("guest/system.img")
        try Data(repeating: 0xFF, count: Data("synthetic-system-disk-payload".utf8).count)
            .write(to: installedDisk)

        let report = repo.verify(systemID: .pixelEdition)
        if case let .invalid(reason) = report {
            #expect(reason.contains("SHA-256 mismatch"))
        } else {
            Issue.record("expected invalid SHA-256 report, got \(report)")
        }

        let catalog = SystemCatalog(bundleResourceURL: bundle, importedSystemsRoot: repoRoot)
        let fallback = try catalog.resolveBoot(profileSystem: .pixelEdition, targetSystem: .pixelEdition)
        #expect(fallback.source == .bundled)
        #expect(fallback.directory.standardizedFileURL == bundledSystem.standardizedFileURL)
        #expect(fallback.aotDisabled == false)
        #expect(fallback.fallbackReason?.contains("SHA-256 mismatch") == true)
        #expect(repo.lastRollbackRecord(for: .pixelEdition)?.action == "fallback")

        // Explicit rollback clears the corrupted external current/ slot.
        let clearOutcome = try repo.rollback(systemID: .pixelEdition)
        if case .clearedToBundledFallback = clearOutcome {
        } else {
            Issue.record("expected clearedToBundledFallback, got \(clearOutcome)")
        }
        #expect(repo.verify(systemID: .pixelEdition) == .absent)
    }
}
