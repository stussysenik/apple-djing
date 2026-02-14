import SwiftUI

/// DJ Set Builder view — placeholder for Phase 4.
struct SetBuilderView: View {
    var body: some View {
        NavigationStack {
            ContentUnavailableView(
                "Set Builder Coming Soon",
                systemImage: "list.bullet.rectangle",
                description: Text("Build DJ sets with key compatibility, BPM matching, and energy flow analysis.")
            )
            .navigationTitle("Set Builder")
        }
    }
}

#Preview {
    SetBuilderView()
}
