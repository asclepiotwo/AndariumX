// SPDX-License-Identifier: GPL-2.0-or-later

import Foundation

/// Stable canonical identifier for a guest operating system line in AndariumX.
public struct SystemID: Hashable, Sendable, Codable, CustomStringConvertible {
    public let rawValue: String

    /// The bundled Andarium 1.3 LineageOS 24 system.
    public static let andariumOriginal = SystemID(unchecked: "andarium-original")
    /// AndariumX Pixel Edition (Google Pixel 10 Pro experience, planned for Phase 3+).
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

    public var isBootable: Bool { status == .available }

    public init(
        id: SystemID,
        kind: SystemKind,
        displayName: String,
        status: SystemStatus,
        imageSource: SystemImageSource,
        capabilities: SystemCapabilities
    ) {
        self.id = id
        self.kind = kind
        self.displayName = displayName
        self.status = status
        self.imageSource = imageSource
        self.capabilities = capabilities
    }
}

/// Errors enforcing strict system/profile isolation before booting any guest.
public enum SystemIsolationError: Error, Equatable, Sendable {
    case systemMismatch(profileSystem: SystemID, targetSystem: SystemID)
    case systemNotBootable(SystemID, status: SystemStatus)
    case missingSystemDirectory(SystemID)
}

/// Registry resolving bundled and future imported Android system directories.
public struct SystemCatalog: Sendable {
    public static let bundledSystemFolderName = "andarium-system"

    public let bundleResourceURL: URL?
    public let importedSystemsRoot: URL?
    public let systems: [SystemDescriptor]

    public init(bundleResourceURL: URL?, importedSystemsRoot: URL? = nil) {
        self.bundleResourceURL = bundleResourceURL
        self.importedSystemsRoot = importedSystemsRoot

        let bundledDirectory = bundleResourceURL?.appendingPathComponent(
            Self.bundledSystemFolderName, isDirectory: true)
        let originalAvailable = bundledDirectory.map(Self.directoryExists) ?? false

        self.systems = [
            SystemDescriptor(
                id: .andariumOriginal,
                kind: .andariumOriginal,
                displayName: "Andarium Original",
                status: originalAvailable ? .available : .unavailable,
                imageSource: .bundled(relativePath: Self.bundledSystemFolderName),
                capabilities: .andariumOriginal
            ),
            SystemDescriptor(
                id: .pixelEdition,
                kind: .pixelEdition,
                displayName: "Pixel Edition",
                status: .pending,
                imageSource: .imported(directoryName: SystemID.pixelEdition.rawValue),
                capabilities: .pixelEditionPlanned
            ),
            SystemDescriptor(
                id: .customSystem,
                kind: .custom,
                displayName: "Custom System",
                status: .pending,
                imageSource: .imported(directoryName: SystemID.customSystem.rawValue),
                capabilities: .customPlanned
            ),
        ]
    }

    /// Standard imported-systems root (`Library/Systems/`), when available.
    public static func standardImportedRoot() -> URL? {
        guard let library = try? FileManager.default.url(
            for: .libraryDirectory, in: .userDomainMask, appropriateFor: nil, create: false)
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
        }
    }

    /// Refuses cross-system boots, unbootable/pending systems, and missing directories.
    public func validateBoot(profileSystem: SystemID, targetSystem: SystemID) throws -> URL {
        guard profileSystem == targetSystem else {
            throw SystemIsolationError.systemMismatch(profileSystem: profileSystem, targetSystem: targetSystem)
        }
        guard let descriptor = descriptor(for: targetSystem) else {
            throw SystemIsolationError.systemNotBootable(targetSystem, status: .unavailable)
        }
        guard descriptor.isBootable else {
            throw SystemIsolationError.systemNotBootable(targetSystem, status: descriptor.status)
        }
        guard let directory = systemDirectory(for: targetSystem), Self.directoryExists(directory) else {
            throw SystemIsolationError.missingSystemDirectory(targetSystem)
        }
        return directory
    }

    private static func directoryExists(_ url: URL) -> Bool {
        var isDirectory: ObjCBool = false
        return FileManager.default.fileExists(atPath: url.path, isDirectory: &isDirectory) && isDirectory.boolValue
    }
}
