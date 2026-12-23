// SPDX-License-Identifier: GPL-2.0-or-later

import AndariumCore
import SwiftUI

/// Honest side-by-side view comparing the selected system's reference hardware
/// profile against the actual Apple Silicon host resources assigned to the guest.
struct HardwareProfileView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let showsDismissButton: Bool

    init(showsDismissButton: Bool = true) {
        self.showsDismissButton = showsDismissButton
    }

    var body: some View {
        let descriptor = model.activeSystemDescriptor
        let reference = descriptor?.referenceHardware
        let guest = model.guest
        let aotStart = model.translatedLibrariesStart()

        NavigationStack {
            List {
                Section("Operating system") {
                    LabeledContent("Operating system") {
                        Text(verbatim: descriptor?.displayName ?? model.activeSystemID.rawValue)
                    }
                    if let stage = descriptor?.stageLabel {
                        LabeledContent("Stage") {
                            Text(verbatim: stage)
                        }
                    }
                    if model.activeDevelopmentPolicy.rootEnabled || model.activeDevelopmentPolicy.localNetworkADBEnabled {
                        LabeledContent("Development profile") {
                            Text("Active")
                                .foregroundStyle(.orange)
                        }
                    }
                }

                Section("Reference hardware") {
                    if let reference {
                        LabeledContent("Device") { Text(verbatim: reference.deviceName) }
                        LabeledContent("SoC") { Text(verbatim: reference.socName) }
                        LabeledContent("CPU") {
                            Text(verbatim: reference.cpuSummary)
                                .multilineTextAlignment(.trailing)
                        }
                        LabeledContent("GPU") {
                            Text(verbatim: reference.gpuSummary)
                                .multilineTextAlignment(.trailing)
                        }
                        LabeledContent("RAM") { Text(verbatim: reference.ramLabel) }
                        LabeledContent("Display") { Text(verbatim: reference.displayLabel) }
                        LabeledContent("Battery") { Text(verbatim: reference.batteryLabel) }
                        LabeledContent("Android version") { Text(verbatim: reference.targetAndroidVersion) }
                    } else {
                        Text("No reference device profile is applied to this system.")
                            .foregroundStyle(.secondary)
                    }
                }

                Section {
                    LabeledContent("Host") {
                        Text(verbatim: "\(model.host.name) (Apple Silicon)")
                    }
                    if let guest {
                        LabeledContent("Assigned RAM") {
                            Text(verbatim: Formats.size(mib: guest.memoryMiB))
                        }
                        LabeledContent("vCPUs") {
                            Text(verbatim: CountWords.vcpus(guest.cores))
                        }
                        LabeledContent("Storage") {
                            Text(verbatim: "\(guest.capacityGiB) GiB")
                        }
                    }
                    if model.memoryLimitBytes > 0 {
                        LabeledContent("Process memory limit") {
                            Text(verbatim: Formats.size(bytes: model.memoryLimitBytes))
                        }
                    }
                    LabeledContent("Effective resolution") {
                        Text(verbatim: effectiveResolutionLabel)
                    }
                    LabeledContent {
                        Text(jitLabel)
                    } label: {
                        Text(verbatim: "JIT")
                    }
                    LabeledContent("AOT policy") {
                        Text(aotLabel(aotStart))
                    }
                } header: {
                    Text("Effective hardware")
                } footer: {
                    Text("Reference specs are descriptive only, never reserve more memory than the device allows, and never spoof hardware attestation.")
                }
            }
            .navigationTitle("Hardware profile")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if showsDismissButton {
                    ToolbarItem(placement: .confirmationAction) {
                        Button("Done") { dismiss() }
                    }
                }
            }
        }
    }

    private var effectiveResolutionLabel: String {
        if let layout = model.resolutionLayout(of: model.resolution, points: model.displayPoints) {
            return "\(layout.width) × \(layout.height) (\(layout.dotsPerInch) dpi)"
        }
        if let factor = model.resolution.resolved(nativeScale: model.screenNativeScale) {
            return String(format: "%.2g×", factor)
        }
        return "Native"
    }

    private var jitLabel: LocalizedStringKey {
        if model.jitStatus.state == .active { return "Active" }
        return model.jitStatus.available ? "Available" : "Unavailable"
    }

    private func aotLabel(_ start: TranslatedLibrariesStart) -> LocalizedStringKey {
        if let boot = model.activeSystemBoot, boot.aotPolicy == .disabledForDerivedImage {
            return "Disabled for derived image"
        }
        return start.statesRelease ? "Preserved" : "Off"
    }
}
