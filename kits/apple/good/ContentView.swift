import SwiftUI

@Observable
final class Model {
    var total = 0.0
}

struct ContentView: View {
    @State private var model = Model()
    @State private var expanded = false

    var body: some View {
        NavigationStack {
            VStack {
                Image("chart").accessibilityLabel("Spending chart")
                Text(model.total, format: .currency(code: "USD"))
                    .font(.body)
                Button("Add", systemImage: "plus") { expanded.toggle() }
            }
        }
    }
}

#Preview { ContentView() }
