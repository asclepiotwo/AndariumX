// SPDX-License-Identifier: GPL-2.0-or-later

import Foundation
import Testing

@testable import AndariumCore

struct SystemsTests {
    private func temporaryDirectory() throws -> URL {
        let url = FileManager.default.temporaryDirectory
            .appendingPathComponent("andariumx-systems-\(UUID().uuidString)", isDirectory: true)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true)
        return url
    }

    @Test func systemIDValidatesCanonicalFormatAndRejectsUnsafeStrings() throws {
        #expect(SystemID("andarium-original") == .andariumOriginal)
        #expect(SystemID("pixel-edition") == .pixelEdition)
        #expect(SystemID("custom-rom-1") != nil)

        for invalid in ["", "PixelEdition", "../escape", "bad/slash", "has space", "-leading-dash", String(repeating: "a", count: 65)] {
            #expect(SystemID(invalid) == nil, "expected rejection for \(invalid)")
        }

        let encoded = try JSONEncoder().encode(SystemID.pixelEdition)
        #expect(try JSONDecoder().decode(SystemID.self, from: encoded) == .pixelEdition)

        let badJSON = Data("\"../bad\"".utf8)
        #expect(throws: DecodingError.self) {
            try JSONDecoder().decode(SystemID.self, from: badJSON)
        }
    }

    @Test func defaultCatalogExposesAndariumOriginalOnlyWhenBundledFolderExists() throws {
        let emptyBundle = try temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: emptyBundle) }

        let unavailableCatalog = SystemCatalog(bundleResourceURL: emptyBundle)
        #expect(unavailableCatalog.descriptor(for: .andariumOriginal)?.status == .unavailable)
        #expect(unavailableCatalog.descriptor(for: .andariumOriginal)?.isBootable == false)
        #expect(unavailableCatalog.descriptor(for: .pixelEdition)?.status == .pending)
        #expect(unavailableCatalog.descriptor(for: .pixelEdition)?.isBootable == false)
        #expect(unavailableCatalog.descriptor(for: .customSystem)?.status == .pending)
        #expect(unavailableCatalog.descriptor(for: .customSystem)?.isBootable == false)

        let bundledSystem = emptyBundle.appendingPathComponent(SystemCatalog.bundledSystemFolderName, isDirectory: true)
        try FileManager.default.createDirectory(at: bundledSystem, withIntermediateDirectories: true)

        let availableCatalog = SystemCatalog(bundleResourceURL: emptyBundle)
        #expect(availableCatalog.descriptor(for: .andariumOriginal)?.status == .available)
        #expect(availableCatalog.descriptor(for: .andariumOriginal)?.isBootable == true)
        #expect(availableCatalog.descriptor(for: .pixelEdition)?.status == .pending)
        #expect(availableCatalog.descriptor(for: .customSystem)?.status == .pending)
    }

    @Test func validateBootEnforcesSystemIsolationAndDirectoryPresence() throws {
        let bundle = try temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: bundle) }

        let missingCatalog = SystemCatalog(bundleResourceURL: bundle)
        #expect(throws: SystemIsolationError.systemMismatch(profileSystem: .pixelEdition, targetSystem: .andariumOriginal)) {
            try missingCatalog.validateBoot(profileSystem: .pixelEdition, targetSystem: .andariumOriginal)
        }
        #expect(throws: SystemIsolationError.systemNotBootable(.pixelEdition, status: .pending)) {
            try missingCatalog.validateBoot(profileSystem: .pixelEdition, targetSystem: .pixelEdition)
        }
        #expect(throws: SystemIsolationError.systemNotBootable(.customSystem, status: .pending)) {
            try missingCatalog.validateBoot(profileSystem: .customSystem, targetSystem: .customSystem)
        }
        #expect(throws: SystemIsolationError.systemNotBootable(.andariumOriginal, status: .unavailable)) {
            try missingCatalog.validateBoot(profileSystem: .andariumOriginal, targetSystem: .andariumOriginal)
        }

        let bundledSystem = bundle.appendingPathComponent(SystemCatalog.bundledSystemFolderName, isDirectory: true)
        try FileManager.default.createDirectory(at: bundledSystem, withIntermediateDirectories: true)
        let readyCatalog = SystemCatalog(bundleResourceURL: bundle)

        let resolved = try readyCatalog.validateBoot(
            profileSystem: .andariumOriginal, targetSystem: .andariumOriginal)
        #expect(resolved.standardizedFileURL == bundledSystem.standardizedFileURL)
    }

    @Test func virtualMachineStoreBindsSystemIDAndMigratesLegacyRecordsWithoutDataLoss() throws {
        let root = try temporaryDirectory()
        defer { try? FileManager.default.removeItem(at: root) }

        let store = VirtualMachineStore(root: root)
        let original = try store.create(name: "Personal", systemID: .andariumOriginal)
        let pixel = try store.create(name: "Pixel Lab", systemID: .pixelEdition)

        #expect(original.systemID == .andariumOriginal)
        #expect(pixel.systemID == .pixelEdition)
        #expect(original.directory.standardizedFileURL != pixel.directory.standardizedFileURL)
        #expect(VirtualMachineTarget.ordinary.systemID == .andariumOriginal)
        #expect(VirtualMachineTarget.isolated("probe").systemID == .andariumOriginal)
        #expect(VirtualMachineTarget.named(pixel).systemID == .pixelEdition)

        // Legacy schema-1 record without `systemID` migrates non-destructively to `.andariumOriginal`.
        let legacyID = VirtualMachineID()
        let legacyDir = store.directory(of: legacyID)
        try FileManager.default.createDirectory(at: legacyDir, withIntermediateDirectories: true)
        let legacyJSON = """
            {"schema":1,"id":"\(legacyID.rawValue)","name":"Legacy Profile","created":"2026-12-01T00:00:00Z"}
            """
        try Data(legacyJSON.utf8).write(to: legacyDir.appendingPathComponent(VirtualMachineStore.recordName))

        let loadedLegacy = store.machine(legacyID)
        #expect(loadedLegacy?.name == "Legacy Profile")
        #expect(loadedLegacy?.systemID == .andariumOriginal)

        let all = try store.list()
        #expect(Set(all.map(\.id)) == Set([original.id, pixel.id, legacyID]))
    }

    @Test func developmentAccessPolicyAlwaysEnforcesADBAuthentication() throws {
        #expect(DevelopmentAccessPolicy.standard.requireADBAuthentication == true)
        #expect(DevelopmentAccessPolicy.pixelDevelopment.requireADBAuthentication == true)
        #expect(DevelopmentAccessPolicy.pixelDevelopment.adbEnabled == true)
        #expect(DevelopmentAccessPolicy.pixelDevelopment.localNetworkADBEnabled == true)
        #expect(DevelopmentAccessPolicy.pixelDevelopment.autoEnableLocalNetworkADBAuthorized == true)

        let tampered = Data(
            #"{"rootEnabled":true,"adbEnabled":true,"localNetworkADBEnabled":true,"autoEnableLocalNetworkADBAuthorized":true,"requireADBAuthentication":false}"#
                .utf8)
        let decoded = try JSONDecoder().decode(DevelopmentAccessPolicy.self, from: tampered)
        #expect(decoded.requireADBAuthentication == true)
        #expect(decoded.rootEnabled == true)
    }
}
