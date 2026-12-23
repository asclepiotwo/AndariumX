// SPDX-License-Identifier: GPL-2.0-or-later

import AndariumCore
import SwiftUI

/// Management and diagnostics sheet for the three system lines (`Andarium Original`,
/// `Pixel Edition`, and `Custom System`), including `Library/Systems/` integrity
/// checks, per-system AOT policy, and safe rollback controls.
struct AndariumXSystemsView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    @State private var statusMessages: [SystemID: String] = [:]
    @State private var confirmRollbackID: SystemID?
    let showsDismissButton: Bool

    init(showsDismissButton: Bool = true) {
        self.showsDismissButton = showsDismissButton
    }

    var body: some View {
        NavigationStack {
            List {
                ForEach(model.systemCatalog.systems) { descriptor in
                    systemSection(descriptor)
                }
                Section {
                } footer: {
                    Text("Switching systems applies when you close and reopen AndariumX. The original base system remains preserved.")
                }
            }
            .navigationTitle("Systems")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if showsDismissButton {
                    ToolbarItem(placement: .confirmationAction) {
                        Button("Done") { dismiss() }
                    }
                }
            }
            .confirmationDialog(
                "Safe rollback",
                isPresented: Binding(
                    get: { confirmRollbackID != nil },
                    set: { if !$0 { confirmRollbackID = nil } }),
                titleVisibility: .visible
            ) {
                Button("Safe rollback", role: .destructive) {
                    if let id = confirmRollbackID {
                        statusMessages[id] = model.rollbackSystem(id)
                    }
                    confirmRollbackID = nil
                }
                Button("Cancel", role: .cancel) { confirmRollbackID = nil }
            }
        }
    }

    private func systemSection(_ descriptor: SystemDescriptor) -> some View {
        let isActive = model.activeSystemID == descriptor.id
        let isPending = descriptor.status == .pending
        let repo = model.systemCatalog.repository
        let rollbackRecord = repo.lastRollbackRecord(for: descriptor.id)
        let hasExternalDirectory = repo.currentDirectory(for: descriptor.id).map {
            FileManager.default.fileExists(atPath: $0.path)
        } ?? false

        return Section {
            HStack(spacing: 12) {
                IconTile(
                    symbol: iconName(for: descriptor.kind),
                    color: isPending ? .gray : (isActive ? .accentColor : .secondary)
                )
                VStack(alignment: .leading, spacing: 2) {
                    Text(verbatim: descriptor.displayName)
                        .font(.headline)
                        .foregroundStyle(isPending ? .secondary : .primary)
                    if let stage = descriptor.stageLabel {
                        Text(verbatim: stage)
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }
                Spacer(minLength: 8)
                statusBadge(for: descriptor, isActive: isActive)
            }

            if !isPending {
                LabeledContent("Image source") {
                    Text(sourceLabel(descriptor: descriptor, isActive: isActive, hasExternal: hasExternalDirectory))
                }
                LabeledContent("AOT policy") {
                    Text(aotLabel(descriptor: descriptor, isActive: isActive))
                }
            }

            if let fallback = isActive ? model.activeSystemBoot?.fallbackReason : nil {
                Label {
                    Text(verbatim: fallback)
                        .font(.footnote)
                        .foregroundStyle(.orange)
                } icon: {
                    Image(systemName: "exclamationmark.triangle.fill")
                        .foregroundStyle(.orange)
                }
            } else if let record = rollbackRecord {
                LabeledContent {
                    Text(verbatim: record.reason)
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.trailing)
                } label: {
                    Text(verbatim: record.action)
                }
            }

            if let message = statusMessages[descriptor.id] {
                Text(verbatim: message)
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            if !isPending {
                Button {
                    statusMessages[descriptor.id] = model.verifySystemIntegrity(descriptor.id)
                } label: {
                    Label("Check integrity", systemImage: "checkmark.shield")
                }
                .accessibilityIdentifier("system-verify-\(descriptor.id.rawValue)")

                if hasExternalDirectory || rollbackRecord != nil {
                    Button(role: .destructive) {
                        confirmRollbackID = descriptor.id
                    } label: {
                        Label("Safe rollback", systemImage: "arrow.uturn.backward.circle")
                    }
                    .accessibilityIdentifier("system-rollback-\(descriptor.id.rawValue)")
                }
            }
        }
    }

    private func iconName(for kind: SystemKind) -> String {
        switch kind {
        case .andariumOriginal: "shippingbox.fill"
        case .pixelEdition: "sparkles.rectangle.stack.fill"
        case .custom: "externaldrive.badge.plus"
        }
    }

    @ViewBuilder
    private func statusBadge(for descriptor: SystemDescriptor, isActive: Bool) -> some View {
        let text: LocalizedStringKey = if isActive {
            "Active"
        } else {
            switch descriptor.status {
            case .available: "Available"
            case .pending: "Coming soon"
            case .unavailable: "Unavailable"
            }
        }
        let color: Color = isActive ? .accentColor : (descriptor.status == .available ? .green : .secondary)
        Text(text)
            .font(.caption.weight(.semibold))
            .foregroundStyle(color)
            .padding(.horizontal, 8)
            .padding(.vertical, 3)
            .background(color.opacity(0.14), in: Capsule())
    }

    private func sourceLabel(
        descriptor: SystemDescriptor, isActive: Bool, hasExternal: Bool
    ) -> LocalizedStringKey {
        if hasExternal { return "External image" }
        if isActive, case .external = model.activeSystemBoot?.source { return "External image" }
        return "Bundled image"
    }

    private func aotLabel(descriptor: SystemDescriptor, isActive: Bool) -> LocalizedStringKey {
        if isActive, let boot = model.activeSystemBoot {
            switch boot.aotPolicy {
            case .preserveBundled: return boot.aotDisabled ? "Off" : "Preserved"
            case .disabledForDerivedImage: return "Disabled for derived image"
            case .userDisabled: return "Off"
            }
        }
        if case .imported = descriptor.imageSource {
            return "Disabled for derived image"
        }
        return "Preserved"
    }
}
