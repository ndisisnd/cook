import SwiftUI

struct SettingsView: View {
    @AppStorage("autosave") private var autosave = true

    var body: some View {
        Form {
            Toggle("Autosave", isOn: $autosave)
        }
        .padding(20)
        .frame(width: 360)
    }
}
