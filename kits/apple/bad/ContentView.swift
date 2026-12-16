import SwiftUI

final class Model: ObservableObject {
    @Published var total = 0.0
}

struct ContentView: View {
    @StateObject var model = Model()
    @State var expanded = false

    var body: some View {
        NavigationView {
            VStack {
                Image("chart")
                Text(String(format: "%.2f", model.total))
                    .font(.system(size: 17))
                Image(systemName: "plus").onTapGesture { expanded.toggle() }
            }
        }
    }
}

struct ContentView_Previews: PreviewProvider {
    static var previews: some View { ContentView() }
}
