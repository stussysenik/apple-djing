import SwiftUI

/// NLP search view — placeholder for Phase 3.
struct SearchView: View {
    @State private var query = ""

    var body: some View {
        NavigationStack {
            VStack(spacing: 20) {
                // NLP search bar
                HStack {
                    Image(systemName: "magnifyingglass")
                        .foregroundStyle(.secondary)
                    TextField("e.g. segments in C# bpm 126 heavy bass", text: $query)
                        .textFieldStyle(.plain)
                }
                .padding()
                .background(.ultraThinMaterial)
                .clipShape(RoundedRectangle(cornerRadius: 12))
                .padding(.horizontal)

                // Phase 3 placeholder
                ContentUnavailableView(
                    "NLP Search Coming Soon",
                    systemImage: "text.magnifyingglass",
                    description: Text("Search by key, BPM, energy, bass, mood, and more using natural language queries.")
                )
            }
            .navigationTitle("Search")
        }
    }
}

#Preview {
    SearchView()
}
