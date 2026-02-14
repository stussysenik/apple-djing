import SwiftUI

struct AnalysisProgressView: View {
    let jobId: String
    @StateObject private var ws = WebSocketClient()
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            VStack(spacing: 30) {
                // Animated waveform icon
                Image(systemName: "waveform")
                    .font(.system(size: 60))
                    .foregroundStyle(.blue)
                    .symbolEffect(.variableColor.iterative, isActive: !ws.isComplete)

                // Stage label
                Text(stageLabel)
                    .font(.headline)

                // Progress bar
                ProgressView(value: ws.progress)
                    .progressViewStyle(.linear)
                    .frame(maxWidth: 250)

                Text(String(format: "%.0f%%", ws.progress * 100))
                    .font(.title2)
                    .fontWeight(.bold)
                    .foregroundStyle(.blue)

                if ws.isComplete {
                    Label("Analysis Complete", systemImage: "checkmark.circle.fill")
                        .font(.title3)
                        .foregroundStyle(.green)
                }

                if let error = ws.error {
                    Label(error, systemImage: "exclamationmark.triangle")
                        .font(.caption)
                        .foregroundStyle(.red)
                }
            }
            .padding()
            .navigationTitle("Analyzing")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") {
                        ws.disconnect()
                        dismiss()
                    }
                }
            }
            .onAppear {
                ws.connect(jobId: jobId)
            }
            .onDisappear {
                ws.disconnect()
            }
        }
    }

    private var stageLabel: String {
        switch ws.stage {
        case "searching": return "Searching for song..."
        case "extracting_metadata": return "Extracting metadata..."
        case "downloading_audio": return "Streaming audio..."
        case "analyzing_rhythm": return "Detecting BPM & beats..."
        case "analyzing_tonal": return "Analyzing key & harmony..."
        case "analyzing_energy": return "Measuring energy & spectrum..."
        case "storing_results": return "Saving analysis..."
        case "completed": return "Done!"
        case "error": return "Error occurred"
        default: return "Processing..."
        }
    }
}

#Preview {
    AnalysisProgressView(jobId: "test-123")
}
