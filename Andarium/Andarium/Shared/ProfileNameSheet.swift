// SPDX-License-Identifier: GPL-2.0-or-later

import AndariumCore
import SwiftUI

/// The sheet that names a new profile and selects its operating system line:
/// `Andarium Original`, `Pixel Edition` (Layer 1 · Pixel 10 Pro), or the
/// disabled `Custom System` placeholder. Create stays off while the name
/// cannot be used, and why shows as it is typed.
struct ProfileNameSheet: View {
    @Environment(AppModel.self) private var model
    @FocusState private var focused: Bool

    var body: some View {
        if let switcher = model.machines {
            sheet(switcher)
        }
    }

    private func sheet(_ switcher: VirtualMachineSwitcher) -> some View {
        @Bindable var switcher = switcher
        let count = VirtualMachineName.trimmed(switcher.draft).count
        let refusal = switcher.draftRefusal
        let tooLong = switcher.isDraftTooLong
        return NavigationStack {
            Form {
                Section {
                    HStack {
                        TextField("Name", text: $switcher.draft)
                            .focused($focused)
                            .autocorrectionDisabled()
                            .submitLabel(.done)
                            // Return creates, or keeps the field where it cannot.
                            .onSubmit { if switcher.canCreate { switcher.create() } else { focused = true } }
                            .accessibilityIdentifier("profile-name")
                        Text(verbatim: "\(count)/\(VirtualMachineName.maximumLength)")
                            .font(.footnote)
                            .monospacedDigit()
                            // Red where the refusal says so: a name can be too long in
                            // bytes with fewer characters than the limit.
                            .foregroundStyle(tooLong ? Color.red : Color.secondary)
                            .accessibilityHidden(true)
                    }
                } footer: {
                    VStack(alignment: .leading, spacing: 6) {
                        if let refusal {
                            Label(refusal, systemImage: "exclamationmark.circle.fill")
                                .foregroundStyle(.red)
                        } else {
                            Text(VirtualMachineWords.tooLong)
                        }
                        Text(ProfileWords.eachHasItsOwn)
                    }
                }

                Section("Operating system") {
                    ForEach(model.systemCatalog.systems) { descriptor in
                        systemRow(descriptor, switcher: switcher)
                    }
                }

                if switcher.draftSystemID == .pixelEdition {
                    Section {
                        Toggle(isOn: $switcher.draftDevelopmentProfile) {
                            Text("Development profile")
                        }
                        .accessibilityIdentifier("profile-development-toggle")
                    } footer: {
                        Text("Assists with Magisk root and LAN ADB while keeping RSA authentication and local network restriction mandatory.")
                    }
                }
            }
            .navigationTitle("New profile")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { switcher.cancelCreate() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Create") { switcher.create() }
                        .disabled(!switcher.canCreate)
                        .accessibilityIdentifier("profile-create")
                }
            }
        }
        .presentationDetents([.medium, .large])
        .onAppear { focused = true }
        .onChange(of: refusal) { _, said in
            if let said { AccessibilityNotification.Announcement(said).post() }
        }
    }

    private func systemRow(_ descriptor: SystemDescriptor, switcher: VirtualMachineSwitcher) -> some View {
        let isPending = descriptor.status == .pending
        let isSelected = switcher.draftSystemID == descriptor.id
        return Button {
            guard !isPending else { return }
            switcher.draftSystemID = descriptor.id
            if descriptor.id != .pixelEdition {
                switcher.draftDevelopmentProfile = false
            }
        } label: {
            HStack(spacing: 12) {
                VStack(alignment: .leading, spacing: 2) {
                    Text(verbatim: descriptor.displayName)
                        .font(.body.weight(isSelected ? .semibold : .regular))
                        .foregroundStyle(isPending ? Color.secondary : Color.primary)
                    if let stage = descriptor.stageLabel {
                        Text(verbatim: stage)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }
                Spacer(minLength: 8)
                if isPending {
                    Text("Coming soon")
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(.secondary)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(Color.secondary.opacity(0.14), in: Capsule())
                } else if isSelected {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(Color.accentColor)
                }
            }
            .contentShape(.rect)
        }
        .buttonStyle(.plain)
        .disabled(isPending)
        .accessibilityIdentifier("profile-system-\(descriptor.id.rawValue)")
    }
}
