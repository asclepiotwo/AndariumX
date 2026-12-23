// SPDX-License-Identifier: GPL-2.0-or-later

import CryptoKit
import Foundation

/// Stable canonical identifier for a guest operating system line in AndariumX.
public struct SystemID: Hashable, Sendable, Codable, CustomStringConvertible {
    public let rawValue: String

    /// The bundled Andarium 1.3 LineageOS 24 system.
    public static let andariumOriginal = SystemID(unchecked: "andarium-original")
    /// AndariumX Pixel Edition (Google Pixel 10 Pro experience; Layer 1 in Phase 3).
    public static let pixelEdition = SystemID(unchecked: "pixel-edition")
    /// Future user-imported compatible Android system placeholder.
    public static let customSystem = SystemID(unchecked: "custom-system")

    private init(unchecked rawValue: String) {
        self.rawValue = rawValue
    }

    public init?(_ text: String) {
        guard Self.isCanonical(text) else { return nil }
        self.rawValue = text
    }

    public static func isCanonical(_ text: String) -> Bool {
        let scalars = Array(text.unicodeScalars)
        guard !scalars.isEmpty, scalars.count <= 64, let first = scalars.first else { return false }
        let isAlphaNum: (Unicode.Scalar) -> Bool = {
            ($0.value >= 0x61 && $0.value <= 0x7A) || ($0.value >= 0x30 && $0.value <= 0x39)
        }
        guard isAlphaNum(first) else { return false }
        return scalars.allSatisfy { isAlphaNum($0) || $0.value == 0x2D }
    }

    public init(from decoder: any Decoder) throws {
        let text = try decoder.singleValueContainer().decode(String.self)
        guard let id = Self(text) else {
            throw DecodingError.dataCorrupted(
                DecodingError.Context(codingPath: decoder.codingPath, debugDescription: "not a system identifier"))
        }
        self = id
    }

    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }

    public var description: String { rawValue }
}

/// High-level category of a system registered in AndariumX.
public enum SystemKind: String, Codable, Equatable, Sendable {
    case andariumOriginal
    case pixelEdition
    case custom
}

/// Availability status of a system descriptor in this build.
public enum SystemStatus: String, Codable, Equatable, Sendable {
    case available
    case pending
    case unavailable
}

/// Where a system's base read-only images live.
public enum SystemImageSource: Equatable, Sendable, Codable {
    case bundled(relativePath: String)
    case imported(directoryName: String)
}

/// Ahead-of-time (AOT) execution policy for a system or external image.
public enum SystemAOTPolicy: String, Codable, Equatable, Sendable {
    /// Keep the bundled `UmlArm64Aot.framework` active (valid when `system.img` is unmodified).
    case preserveBundled
    /// Cleanly disable AOT (`android_aot_disabled = 1`) for derived images without a matching blob.
    case disabledForDerivedImage
    /// Explicitly disabled by profile or user policy.
    case userDisabled

    public func disablesAOT(envKeptOut: Bool) -> Bool {
        switch self {
        case .preserveBundled: envKeptOut
        case .disabledForDerivedImage, .userDisabled: true
        }
    }
}

/// Reference hardware profile displayed honestly alongside the real Apple Silicon host.
public struct ReferenceHardwareSpec: Equatable, Sendable, Codable {
    public var deviceName: String
    public var socName: String
    public var cpuSummary: String
    public var gpuSummary: String
    public var ramLabel: String
    public var displayLabel: String
    public var batteryLabel: String
    public var targetAndroidVersion: String

    public init(
        deviceName: String,
        socName: String,
        cpuSummary: String,
        gpuSummary: String,
        ramLabel: String,
        displayLabel: String,
        batteryLabel: String,
        targetAndroidVersion: String
    ) {
        self.deviceName = deviceName
        self.socName = socName
        self.cpuSummary = cpuSummary
        self.gpuSummary = gpuSummary
        self.ramLabel = ramLabel
        self.displayLabel = displayLabel
        self.batteryLabel = batteryLabel
        self.targetAndroidVersion = targetAndroidVersion
    }

    public static let pixel10Pro = ReferenceHardwareSpec(
        deviceName: "Google Pixel 10 Pro",
        socName: "Google Tensor G5",
        cpuSummary: "1× Cortex-X4 + 5× Cortex-A725 + 2× Cortex-A520",
        gpuSummary: "Imagination PowerVR DXT-48-1536",
        ramLabel: "16 GB LPDDR5X",
        displayLabel: "1280 × 2856 @ 120 Hz",
        batteryLabel: "4870 mAh",
        targetAndroidVersion: "Android 17 (API 37)"
    )
}

/// Declared runtime capabilities of a system line.
public struct SystemCapabilities: Equatable, Sendable, Codable {
    public var supportsRoot: Bool
    public var supportsADB: Bool
    public var supportsLocalNetworkADB: Bool
    public var supportsAOT: Bool
    public var supportsJIT: Bool
    public var supportsSnapshots: Bool

    public init(
        supportsRoot: Bool,
        supportsADB: Bool,
        supportsLocalNetworkADB: Bool,
        supportsAOT: Bool,
        supportsJIT: Bool,
        supportsSnapshots: Bool
    ) {
        self.supportsRoot = supportsRoot
        self.supportsADB = supportsADB
        self.supportsLocalNetworkADB = supportsLocalNetworkADB
        self.supportsAOT = supportsAOT
        self.supportsJIT = supportsJIT
        self.supportsSnapshots = supportsSnapshots
    }

    public static let andariumOriginal = SystemCapabilities(
        supportsRoot: true,
        supportsADB: true,
        supportsLocalNetworkADB: true,
        supportsAOT: true,
        supportsJIT: true,
        supportsSnapshots: true
    )

    public static let pixelEditionPlanned = SystemCapabilities(
        supportsRoot: true,
        supportsADB: true,
        supportsLocalNetworkADB: true,
        supportsAOT: true,
        supportsJIT: true,
        supportsSnapshots: true
    )

    public static let customPlanned = SystemCapabilities(
        supportsRoot: false,
        supportsADB: true,
        supportsLocalNetworkADB: true,
        supportsAOT: false,
        supportsJIT: true,
        supportsSnapshots: true
    )
}

/// Per-profile development and ADB exposure policy.
/// Authentication for ADB can never be disabled by policy or corrupted JSON.
public struct DevelopmentAccessPolicy: Equatable, Sendable, Codable {
    public var rootEnabled: Bool
    public var adbEnabled: Bool
    public var localNetworkADBEnabled: Bool
    public var autoEnableLocalNetworkADBAuthorized: Bool
    public private(set) var requireADBAuthentication: Bool

    public init(
        rootEnabled: Bool = false,
        adbEnabled: Bool = false,
        localNetworkADBEnabled: Bool = false,
        autoEnableLocalNetworkADBAuthorized: Bool = false
    ) {
        self.rootEnabled = rootEnabled
        self.adbEnabled = adbEnabled
        self.localNetworkADBEnabled = localNetworkADBEnabled
        self.autoEnableLocalNetworkADBAuthorized = autoEnableLocalNetworkADBAuthorized
        self.requireADBAuthentication = true
    }

    public init(from decoder: any Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        rootEnabled = try container.decodeIfPresent(Bool.self, forKey: .rootEnabled) ?? false
        adbEnabled = try container.decodeIfPresent(Bool.self, forKey: .adbEnabled) ?? false
        localNetworkADBEnabled = try container.decodeIfPresent(Bool.self, forKey: .localNetworkADBEnabled) ?? false
        autoEnableLocalNetworkADBAuthorized =
            try container.decodeIfPresent(Bool.self, forKey: .autoEnableLocalNetworkADBAuthorized) ?? false
        // Ignore any persisted false value so ADB key authentication always stays enforced.
        _ = try container.decodeIfPresent(Bool.self, forKey: .requireADBAuthentication)
        requireADBAuthentication = true
    }

    public static let standard = DevelopmentAccessPolicy()
    public static let pixelDevelopment = DevelopmentAccessPolicy(
        rootEnabled: true,
        adbEnabled: true,
        localNetworkADBEnabled: true,
        autoEnableLocalNetworkADBAuthorized: true
    )
}

/// Delivery channel for independent system updates without reinstalling the iOS IPA.
public enum SystemUpdateChannel: String, Codable, Equatable, Sendable {
    case bundled
    case importedImage
    case magiskModule
    case adbOverlay
}

/// Provenance record for an installed or staged system image version.
public struct SystemUpdateRecord: Equatable, Sendable, Codable {
    public var version: String
    public var manifestSHA256: String
    public var aotArtifactID: String?
    public var channel: SystemUpdateChannel
    public var installedAt: Date
    public var previousVersion: String?

    public init(
        version: String,
        manifestSHA256: String,
        aotArtifactID: String? = nil,
        channel: SystemUpdateChannel,
        installedAt: Date = Date(),
        previousVersion: String? = nil
    ) {
        self.version = version
        self.manifestSHA256 = manifestSHA256
        self.aotArtifactID = aotArtifactID
        self.channel = channel
        self.installedAt = installedAt
        self.previousVersion = previousVersion
    }
}

/// Metadata describing an operating system line known to AndariumX.
public struct SystemDescriptor: Equatable, Sendable, Identifiable, Codable {
    public let id: SystemID
    public let kind: SystemKind
    public let displayName: String
    public let status: SystemStatus
    public let imageSource: SystemImageSource
    public let capabilities: SystemCapabilities
    public let stageLabel: String?
    public let referenceHardware: ReferenceHardwareSpec?

    public var isBootable: Bool { status == .available }

    public init(
        id: SystemID,
        kind: SystemKind,
        displayName: String,
        status: SystemStatus,
        imageSource: SystemImageSource,
        capabilities: SystemCapabilities,
        stageLabel: String? = nil,
        referenceHardware: ReferenceHardwareSpec? = nil
    ) {
        self.id = id
        self.kind = kind
        self.displayName = displayName
        self.status = status
        self.imageSource = imageSource
        self.capabilities = capabilities
        self.stageLabel = stageLabel
        self.referenceHardware = referenceHardware
    }
}

/// Manifest stored as `andariumx-system.json` inside `Library/Systems/<systemID>/current/`.
public struct SystemManifest: Equatable, Sendable, Codable {
    public static let currentSchemaVersion = 1
    public static let fileName = "andariumx-system.json"
    public static let requiredABI = "arm64-v8a"
    public static let requiredKernelFamily = "android-6.18"

    public var schemaVersion: Int
    public var systemID: SystemID
    public var version: String
    public var baseReleaseID: String
    public var imageSHA256: String
    public var partitionLayoutSHA256: String
    public var abiList: [String]
    public var kernelFamily: String
    public var aotPolicy: SystemAOTPolicy
    public var createdAt: Date

    public init(
        schemaVersion: Int = SystemManifest.currentSchemaVersion,
        systemID: SystemID,
        version: String,
        baseReleaseID: String,
        imageSHA256: String,
        partitionLayoutSHA256: String,
        abiList: [String] = [SystemManifest.requiredABI],
        kernelFamily: String = SystemManifest.requiredKernelFamily,
        aotPolicy: SystemAOTPolicy = .disabledForDerivedImage,
        createdAt: Date = Date()
    ) {
        self.schemaVersion = schemaVersion
        self.systemID = systemID
        self.version = version
        self.baseReleaseID = baseReleaseID
        self.imageSHA256 = imageSHA256
        self.partitionLayoutSHA256 = partitionLayoutSHA256
        self.abiList = abiList
        self.kernelFamily = kernelFamily
        self.aotPolicy = aotPolicy
        self.createdAt = createdAt
    }

    public static func isValidSHA256Hex(_ text: String) -> Bool {
        text.utf8.count == 64 && text.unicodeScalars.allSatisfy { scalar in
            (scalar.value >= 0x30 && scalar.value <= 0x39)
                || (scalar.value >= 0x61 && scalar.value <= 0x66)
                || (scalar.value >= 0x41 && scalar.value <= 0x46)
        }
    }
}

/// Errors thrown while staging, validating, or rolling back external system bundles.
public enum SystemRepositoryError: Error, Equatable, Sendable {
    case repositoryUnavailable
    case invalidManifest(String)
    case unsupportedSchema(Int)
    case systemIDMismatch(expected: SystemID, actual: SystemID)
    case incompatibleABI([String])
    case incompatibleKernel(String)
    case missingRequiredFile(String)
    case invalidPartitionLayout(String)
    case sizeMismatch(file: String, declared: UInt64, actual: UInt64)
    case digestMismatch(file: String, expected: String, actual: String)
    case ioFailed(String)
}

/// Persisted record of the latest fallback or rollback event for diagnostics UI.
public struct SystemRollbackRecord: Equatable, Sendable, Codable {
    public var systemID: SystemID
    public var action: String
    public var reason: String
    public var recordedAt: Date

    public init(systemID: SystemID, action: String, reason: String, recordedAt: Date = Date()) {
        self.systemID = systemID
        self.action = action
        self.reason = reason
        self.recordedAt = recordedAt
    }
}

/// Verification outcome for an external system slot in `Library/Systems/<systemID>/`.
public enum SystemVerificationReport: Equatable, Sendable {
    case absent
    case valid(manifest: SystemManifest, directory: URL)
    case invalid(reason: String)
}

/// Outcome of an explicit safe rollback operation.
public enum SystemRollbackOutcome: Equatable, Sendable {
    case restoredPrevious(manifest: SystemManifest, directory: URL)
    case clearedToBundledFallback(reason: String)
    case nothingToRollBack
}

/// Versioned repository for external system bundles under `Library/Systems/<systemID>/`.
///
/// Layout per system:
/// - `current/`: active verified bundle (`andariumx-system.json`, `release-manifest.json`,
///   `boot/kernel-command-line.txt`, `guest/partition-layout.json`, `guest/system.img`)
/// - `staging/`: temporary copy validated before atomic swap into `current/`
/// - `previous/`: prior active bundle kept for instant rollback
/// - `rollback-record.json`: latest rollback or safe-fallback reason
public struct SystemRepository: Sendable {
    public static let currentDirectoryName = "current"
    public static let stagingDirectoryName = "staging"
    public static let previousDirectoryName = "previous"
    public static let rollbackRecordFileName = "rollback-record.json"
    public static let requiredRelativePaths = [
        "release-manifest.json",
        "boot/kernel-command-line.txt",
        "guest/partition-layout.json",
        "guest/system.img",
    ]
    private static let hashChunkBytes = 1024 * 1024

    public let root: URL?

    public init(root: URL?) {
        self.root = root
    }

    public func systemRoot(for id: SystemID) -> URL? {
        root?.appendingPathComponent(id.rawValue, isDirectory: true)
    }

    public func currentDirectory(for id: SystemID) -> URL? {
        systemRoot(for: id)?.appendingPathComponent(Self.currentDirectoryName, isDirectory: true)
    }

    public func stagingDirectory(for id: SystemID) -> URL? {
        systemRoot(for: id)?.appendingPathComponent(Self.stagingDirectoryName, isDirectory: true)
    }

    public func previousDirectory(for id: SystemID) -> URL? {
        systemRoot(for: id)?.appendingPathComponent(Self.previousDirectoryName, isDirectory: true)
    }

    public func rollbackRecordURL(for id: SystemID) -> URL? {
        systemRoot(for: id)?.appendingPathComponent(Self.rollbackRecordFileName)
    }

    public func hasValidExternal(_ id: SystemID) -> Bool {
        if case .valid = verify(systemID: id) { return true }
        return false
    }

    public func lastRollbackRecord(for id: SystemID) -> SystemRollbackRecord? {
        guard let url = rollbackRecordURL(for: id), let data = try? Data(contentsOf: url) else {
            return nil
        }
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        return try? decoder.decode(SystemRollbackRecord.self, from: data)
    }

    public func recordFallback(systemID: SystemID, action: String = "fallback", reason: String) {
        guard let base = systemRoot(for: systemID), let url = rollbackRecordURL(for: systemID) else { return }
        let fm = FileManager.default
        try? fm.createDirectory(at: base, withIntermediateDirectories: true)
        let record = SystemRollbackRecord(systemID: systemID, action: action, reason: reason)
        let encoder = JSONEncoder()
        encoder.dateEncodingStrategy = .iso8601
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        if let data = try? encoder.encode(record) {
            try? data.write(to: url, options: .atomic)
        }
    }

    /// Validates an external system bundle directory without mutating anything.
    public func verify(systemID: SystemID) -> SystemVerificationReport {
        guard let current = currentDirectory(for: systemID), Self.directoryExists(current) else {
            return .absent
        }
        do {
            let manifestURL = current.appendingPathComponent(SystemManifest.fileName)
            guard FileManager.default.fileExists(atPath: manifestURL.path) else {
                throw SystemRepositoryError.missingRequiredFile(SystemManifest.fileName)
            }
            let manifestData = try Data(contentsOf: manifestURL)
            let manifest = try Self.validateBundle(
                at: current, expectedSystemID: systemID, manifestData: manifestData)
            return .valid(manifest: manifest, directory: current)
        } catch {
            return .invalid(reason: Self.describe(error))
        }
    }

    /// Copies `sourceDirectory` into `staging/`, validates manifest/layout/SHA-256,
    /// rotates `current/` -> `previous/`, and atomically promotes `staging/` -> `current/`.
    @discardableResult
    public func stageAndActivate(
        systemID: SystemID,
        manifestData: Data,
        sourceDirectory: URL
    ) throws -> SystemManifest {
        guard let base = systemRoot(for: systemID),
              let staging = stagingDirectory(for: systemID),
              let current = currentDirectory(for: systemID),
              let previous = previousDirectory(for: systemID)
        else {
            throw SystemRepositoryError.repositoryUnavailable
        }

        let fm = FileManager.default
        do {
            try fm.createDirectory(at: base, withIntermediateDirectories: true)
            if fm.fileExists(atPath: staging.path) {
                try fm.removeItem(at: staging)
            }
            try fm.copyItem(at: sourceDirectory, to: staging)
            let manifestURL = staging.appendingPathComponent(SystemManifest.fileName)
            try manifestData.write(to: manifestURL, options: .atomic)
        } catch {
            try? fm.removeItem(at: staging)
            throw SystemRepositoryError.ioFailed(error.localizedDescription)
        }

        let manifest: SystemManifest
        do {
            manifest = try Self.validateBundle(
                at: staging, expectedSystemID: systemID, manifestData: manifestData)
        } catch {
            try? fm.removeItem(at: staging)
            throw error
        }

        // Rotate current -> previous and promote staging -> current; restore previous on failure.
        let hadCurrent = fm.fileExists(atPath: current.path)
        let hadPrevious = fm.fileExists(atPath: previous.path)
        let stalePrevious = base.appendingPathComponent("previous.old-\(UUID().uuidString)", isDirectory: true)
        do {
            if hadPrevious {
                try fm.moveItem(at: previous, to: stalePrevious)
            }
            if hadCurrent {
                try fm.moveItem(at: current, to: previous)
            }
            do {
                try fm.moveItem(at: staging, to: current)
            } catch {
                if hadCurrent, fm.fileExists(atPath: previous.path) {
                    try? fm.moveItem(at: previous, to: current)
                }
                if hadPrevious, fm.fileExists(atPath: stalePrevious.path) {
                    try? fm.moveItem(at: stalePrevious, to: previous)
                }
                try? fm.removeItem(at: staging)
                throw error
            }
            if fm.fileExists(atPath: stalePrevious.path) {
                try? fm.removeItem(at: stalePrevious)
            }
        } catch let repoError as SystemRepositoryError {
            throw repoError
        } catch {
            throw SystemRepositoryError.ioFailed(error.localizedDescription)
        }

        return manifest
    }

    /// Restores `previous/` when present and valid, or removes an invalid `current/`
    /// so subsequent boots fall back safely to the bundled `andarium-system/`.
    @discardableResult
    public func rollback(systemID: SystemID) throws -> SystemRollbackOutcome {
        guard let base = systemRoot(for: systemID),
              let current = currentDirectory(for: systemID),
              let previous = previousDirectory(for: systemID)
        else {
            throw SystemRepositoryError.repositoryUnavailable
        }
        let fm = FileManager.default
        let hasCurrent = fm.fileExists(atPath: current.path)
        let hasPrevious = fm.fileExists(atPath: previous.path)

        if hasPrevious {
            let prevManifestURL = previous.appendingPathComponent(SystemManifest.fileName)
            if let prevData = try? Data(contentsOf: prevManifestURL),
               let prevManifest = try? Self.validateBundle(
                   at: previous, expectedSystemID: systemID, manifestData: prevData)
            {
                let displaced = base.appendingPathComponent("rolled-back-\(UUID().uuidString)", isDirectory: true)
                do {
                    if hasCurrent {
                        try fm.moveItem(at: current, to: displaced)
                    }
                    try fm.moveItem(at: previous, to: current)
                    if fm.fileExists(atPath: displaced.path) {
                        try? fm.removeItem(at: displaced)
                    }
                    recordFallback(
                        systemID: systemID, action: "rollback",
                        reason: "Restored previous version \(prevManifest.version)")
                    return .restoredPrevious(manifest: prevManifest, directory: current)
                } catch {
                    throw SystemRepositoryError.ioFailed(error.localizedDescription)
                }
            }
        }

        if hasCurrent {
            do {
                try fm.removeItem(at: current)
                let reason = "Cleared external bundle to fall back to bundled system"
                recordFallback(systemID: systemID, action: "rollback-to-bundled", reason: reason)
                return .clearedToBundledFallback(reason: reason)
            } catch {
                throw SystemRepositoryError.ioFailed(error.localizedDescription)
            }
        }

        return .nothingToRollBack
    }

    public static func decodeManifest(_ data: Data) throws -> SystemManifest {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601
        do {
            return try decoder.decode(SystemManifest.self, from: data)
        } catch {
            throw SystemRepositoryError.invalidManifest(error.localizedDescription)
        }
    }

    public static func validateBundle(
        at directory: URL,
        expectedSystemID: SystemID,
        manifestData: Data
    ) throws -> SystemManifest {
        let manifest = try decodeManifest(manifestData)
        guard manifest.schemaVersion == SystemManifest.currentSchemaVersion else {
            throw SystemRepositoryError.unsupportedSchema(manifest.schemaVersion)
        }
        guard manifest.systemID == expectedSystemID else {
            throw SystemRepositoryError.systemIDMismatch(expected: expectedSystemID, actual: manifest.systemID)
        }
        guard !manifest.version.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw SystemRepositoryError.invalidManifest("version is empty")
        }
        guard !manifest.baseReleaseID.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw SystemRepositoryError.invalidManifest("baseReleaseID is empty")
        }
        guard SystemManifest.isValidSHA256Hex(manifest.imageSHA256) else {
            throw SystemRepositoryError.invalidManifest("imageSHA256 is not a valid 64-hex SHA-256 digest")
        }
        guard SystemManifest.isValidSHA256Hex(manifest.partitionLayoutSHA256) else {
            throw SystemRepositoryError.invalidManifest("partitionLayoutSHA256 is not a valid 64-hex SHA-256 digest")
        }
        guard manifest.abiList.contains(SystemManifest.requiredABI) else {
            throw SystemRepositoryError.incompatibleABI(manifest.abiList)
        }
        guard manifest.kernelFamily == SystemManifest.requiredKernelFamily else {
            throw SystemRepositoryError.incompatibleKernel(manifest.kernelFamily)
        }

        let fm = FileManager.default
        for relPath in requiredRelativePaths {
            let fileURL = directory.appendingPathComponent(relPath)
            guard fm.fileExists(atPath: fileURL.path) else {
                throw SystemRepositoryError.missingRequiredFile(relPath)
            }
        }

        let layoutURL = directory.appendingPathComponent("guest/partition-layout.json")
        let layoutData = try Data(contentsOf: layoutURL)
        let layoutSHA = sha256Hex(data: layoutData)
        guard layoutSHA == manifest.partitionLayoutSHA256.lowercased() else {
            throw SystemRepositoryError.digestMismatch(
                file: "guest/partition-layout.json",
                expected: manifest.partitionLayoutSHA256.lowercased(),
                actual: layoutSHA)
        }

        let declaredSize = try parseSystemDiskDeclaredSize(layoutData: layoutData)
        let diskURL = directory.appendingPathComponent("guest/system.img")
        let diskAttrs = try fm.attributesOfItem(atPath: diskURL.path)
        let actualSize = (diskAttrs[.size] as? NSNumber)?.uint64Value ?? 0
        guard actualSize == declaredSize else {
            throw SystemRepositoryError.sizeMismatch(
                file: "guest/system.img", declared: declaredSize, actual: actualSize)
        }

        let diskSHA = try sha256Hex(fileURL: diskURL)
        guard diskSHA == manifest.imageSHA256.lowercased() else {
            throw SystemRepositoryError.digestMismatch(
                file: "guest/system.img",
                expected: manifest.imageSHA256.lowercased(),
                actual: diskSHA)
        }

        return manifest
    }

    public static func sha256Hex(data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    public static func sha256Hex(fileURL: URL) throws -> String {
        let handle = try FileHandle(forReadingFrom: fileURL)
        defer { try? handle.close() }
        var hasher = SHA256()
        while true {
            let chunk = try handle.read(upToCount: hashChunkBytes) ?? Data()
            if chunk.isEmpty { break }
            hasher.update(data: chunk)
        }
        return hasher.finalize().map { String(format: "%02x", $0) }.joined()
    }

    private static func parseSystemDiskDeclaredSize(layoutData: Data) throws -> UInt64 {
        guard let object = try? JSONSerialization.jsonObject(with: layoutData) as? [String: Any],
              let systemDisk = object["system_disk"] as? [String: Any],
              let declared = (systemDisk["size_bytes"] as? NSNumber)?.uint64Value,
              declared > 0
        else {
            throw SystemRepositoryError.invalidPartitionLayout("missing system_disk.size_bytes")
        }
        return declared
    }

    private static func directoryExists(_ url: URL) -> Bool {
        var isDirectory: ObjCBool = false
        return FileManager.default.fileExists(atPath: url.path, isDirectory: &isDirectory) && isDirectory.boolValue
    }

    static func describe(_ error: Error) -> String {
        switch error {
        case let repoError as SystemRepositoryError:
            switch repoError {
            case .repositoryUnavailable: return "external systems repository is unavailable"
            case let .invalidManifest(reason): return "invalid manifest: \(reason)"
            case let .unsupportedSchema(version): return "unsupported manifest schema \(version)"
            case let .systemIDMismatch(expected, actual):
                return "manifest systemID \(actual.rawValue) does not match \(expected.rawValue)"
            case let .incompatibleABI(abis):
                return "incompatible ABI list: \(abis.joined(separator: ", "))"
            case let .incompatibleKernel(kernel):
                return "incompatible kernel family: \(kernel)"
            case let .missingRequiredFile(file): return "missing required file: \(file)"
            case let .invalidPartitionLayout(reason): return "invalid partition layout: \(reason)"
            case let .sizeMismatch(file, declared, actual):
                return "\(file) size mismatch: actual \(actual) != declared \(declared)"
            case let .digestMismatch(file, expected, actual):
                return "\(file) SHA-256 mismatch: expected \(expected), got \(actual)"
            case let .ioFailed(reason): return "I/O failure: \(reason)"
            }
        default:
            return error.localizedDescription
        }
    }
}

/// Source actually chosen when booting a system profile.
public enum SystemBootSource: Equatable, Sendable {
    case bundled
    case external(SystemManifest)
}

/// Full verified boot resolution including AOT policy and any fallback reason.
public struct SystemBootResolution: Equatable, Sendable {
    public let descriptor: SystemDescriptor
    public let directory: URL
    public let source: SystemBootSource
    public let aotPolicy: SystemAOTPolicy
    public let aotDisabled: Bool
    public let fallbackReason: String?

    public init(
        descriptor: SystemDescriptor,
        directory: URL,
        source: SystemBootSource,
        aotPolicy: SystemAOTPolicy,
        aotDisabled: Bool,
        fallbackReason: String? = nil
    ) {
        self.descriptor = descriptor
        self.directory = directory
        self.source = source
        self.aotPolicy = aotPolicy
        self.aotDisabled = aotDisabled
        self.fallbackReason = fallbackReason
    }
}

/// Errors enforcing strict system/profile isolation before booting any guest.
public enum SystemIsolationError: Error, Equatable, Sendable {
    case systemMismatch(profileSystem: SystemID, targetSystem: SystemID)
    case systemNotBootable(SystemID, status: SystemStatus)
    case missingSystemDirectory(SystemID)
}

/// Registry resolving bundled and external `Library/Systems/` Android system directories.
public struct SystemCatalog: Sendable {
    public static let bundledSystemFolderName = "andarium-system"

    public let bundleResourceURL: URL?
    public let importedSystemsRoot: URL?
    public let repository: SystemRepository
    public let systems: [SystemDescriptor]

    public init(bundleResourceURL: URL?, importedSystemsRoot: URL? = nil) {
        self.bundleResourceURL = bundleResourceURL
        self.importedSystemsRoot = importedSystemsRoot
        let repo = SystemRepository(root: importedSystemsRoot)
        self.repository = repo

        let bundledDirectory = bundleResourceURL?.appendingPathComponent(
            Self.bundledSystemFolderName, isDirectory: true)
        let originalAvailable = bundledDirectory.map(Self.directoryExists) ?? false
        let pixelHasExternal = repo.hasValidExternal(.pixelEdition)
        let pixelAvailable = originalAvailable || pixelHasExternal
        let pixelStageLabel = pixelHasExternal ? "External image" : "Layer 1 · Pixel 10 Pro"

        self.systems = [
            SystemDescriptor(
                id: .andariumOriginal,
                kind: .andariumOriginal,
                displayName: "Andarium Original",
                status: originalAvailable ? .available : .unavailable,
                imageSource: .bundled(relativePath: Self.bundledSystemFolderName),
                capabilities: .andariumOriginal,
                stageLabel: "LineageOS 24 · Android 17",
                referenceHardware: nil
            ),
            SystemDescriptor(
                id: .pixelEdition,
                kind: .pixelEdition,
                displayName: "Pixel Edition",
                status: pixelAvailable ? .available : .unavailable,
                imageSource: pixelHasExternal
                    ? .imported(directoryName: SystemID.pixelEdition.rawValue)
                    : .bundled(relativePath: Self.bundledSystemFolderName),
                capabilities: .pixelEditionPlanned,
                stageLabel: pixelStageLabel,
                referenceHardware: .pixel10Pro
            ),
            SystemDescriptor(
                id: .customSystem,
                kind: .custom,
                displayName: "Custom System",
                status: .pending,
                imageSource: .imported(directoryName: SystemID.customSystem.rawValue),
                capabilities: .customPlanned,
                stageLabel: "Coming soon",
                referenceHardware: nil
            ),
        ]
    }

    /// Standard imported-systems root (`Library/Systems/`), when available.
    public static func standardImportedRoot() -> URL? {
        guard let library = try? FileManager.default.url(
            for: .libraryDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
        else { return nil }
        return library.appendingPathComponent("Systems", isDirectory: true)
    }

    public func descriptor(for id: SystemID) -> SystemDescriptor? {
        systems.first { $0.id == id }
    }

    public func systemDirectory(for id: SystemID) -> URL? {
        guard let descriptor = descriptor(for: id) else { return nil }
        switch descriptor.imageSource {
        case let .bundled(relativePath):
            return bundleResourceURL?.appendingPathComponent(relativePath, isDirectory: true)
        case let .imported(directoryName):
            return importedSystemsRoot?.appendingPathComponent(directoryName, isDirectory: true)
                .appendingPathComponent(SystemRepository.currentDirectoryName, isDirectory: true)
        }
    }

    /// Resolves the directory, source, and AOT policy for a launch with strict isolation
    /// and safe fallback to the bundled `andarium-system/` when an external image is corrupt.
    public func resolveBoot(
        profileSystem: SystemID,
        targetSystem: SystemID,
        envAOTKeptOut: Bool = false
    ) throws -> SystemBootResolution {
        guard profileSystem == targetSystem else {
            throw SystemIsolationError.systemMismatch(profileSystem: profileSystem, targetSystem: targetSystem)
        }
        guard let descriptor = descriptor(for: targetSystem) else {
            throw SystemIsolationError.systemNotBootable(targetSystem, status: .unavailable)
        }
        guard descriptor.isBootable else {
            throw SystemIsolationError.systemNotBootable(targetSystem, status: descriptor.status)
        }

        let bundledDirectory = bundleResourceURL?.appendingPathComponent(
            Self.bundledSystemFolderName, isDirectory: true)
        let bundledExists = bundledDirectory.map(Self.directoryExists) ?? false

        if targetSystem == .andariumOriginal {
            guard let bundledDirectory, bundledExists else {
                throw SystemIsolationError.missingSystemDirectory(targetSystem)
            }
            let policy: SystemAOTPolicy = .preserveBundled
            return SystemBootResolution(
                descriptor: descriptor,
                directory: bundledDirectory,
                source: .bundled,
                aotPolicy: policy,
                aotDisabled: policy.disablesAOT(envKeptOut: envAOTKeptOut)
            )
        }

        if targetSystem == .pixelEdition {
            switch repository.verify(systemID: .pixelEdition) {
            case let .valid(manifest, externalDirectory):
                return SystemBootResolution(
                    descriptor: descriptor,
                    directory: externalDirectory,
                    source: .external(manifest),
                    aotPolicy: manifest.aotPolicy,
                    aotDisabled: manifest.aotPolicy.disablesAOT(envKeptOut: envAOTKeptOut)
                )
            case let .invalid(reason):
                repository.recordFallback(systemID: .pixelEdition, action: "fallback", reason: reason)
                guard let bundledDirectory, bundledExists else {
                    throw SystemIsolationError.missingSystemDirectory(targetSystem)
                }
                let policy: SystemAOTPolicy = .preserveBundled
                return SystemBootResolution(
                    descriptor: descriptor,
                    directory: bundledDirectory,
                    source: .bundled,
                    aotPolicy: policy,
                    aotDisabled: policy.disablesAOT(envKeptOut: envAOTKeptOut),
                    fallbackReason: reason
                )
            case .absent:
                guard let bundledDirectory, bundledExists else {
                    throw SystemIsolationError.missingSystemDirectory(targetSystem)
                }
                // Layer 1 runs on the intact bundled system.img, keeping bundled AOT active.
                let policy: SystemAOTPolicy = .preserveBundled
                return SystemBootResolution(
                    descriptor: descriptor,
                    directory: bundledDirectory,
                    source: .bundled,
                    aotPolicy: policy,
                    aotDisabled: policy.disablesAOT(envKeptOut: envAOTKeptOut)
                )
            }
        }

        guard let directory = systemDirectory(for: targetSystem), Self.directoryExists(directory) else {
            throw SystemIsolationError.missingSystemDirectory(targetSystem)
        }
        return SystemBootResolution(
            descriptor: descriptor,
            directory: directory,
            source: .bundled,
            aotPolicy: .disabledForDerivedImage,
            aotDisabled: true
        )
    }

    /// Backwards-compatible helper returning only the resolved boot directory.
    public func validateBoot(profileSystem: SystemID, targetSystem: SystemID) throws -> URL {
        try resolveBoot(profileSystem: profileSystem, targetSystem: targetSystem).directory
    }

    private static func directoryExists(_ url: URL) -> Bool {
        var isDirectory: ObjCBool = false
        return FileManager.default.fileExists(atPath: url.path, isDirectory: &isDirectory) && isDirectory.boolValue
    }
}
