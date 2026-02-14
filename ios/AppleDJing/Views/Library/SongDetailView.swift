import SwiftUI

struct SongDetailView: View {
    let song: SongResponse
    @State private var segments: [SegmentResponse] = []
    @State private var isLoadingSegments = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                // Header
                headerSection

                // Key metrics
                if song.analysisStatus == "completed" {
                    metricsGrid
                    Divider()
                    segmentsSection
                }
            }
            .padding()
        }
        .navigationTitle(song.title)
        .navigationBarTitleDisplayMode(.inline)
        .task {
            await loadSegments()
        }
    }

    // MARK: - Header

    private var headerSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(song.title)
                .font(.title)
                .fontWeight(.bold)
            Text(song.artist ?? "Unknown Artist")
                .font(.title3)
                .foregroundStyle(.secondary)

            if let duration = song.durationSeconds {
                let minutes = Int(duration) / 60
                let seconds = Int(duration) % 60
                Text(String(format: "%d:%02d", minutes, seconds))
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            StatusBadge(status: song.analysisStatus)
        }
    }

    // MARK: - Metrics Grid

    private var metricsGrid: some View {
        LazyVGrid(columns: [
            GridItem(.flexible()),
            GridItem(.flexible()),
        ], spacing: 12) {
            MetricCard(title: "BPM", value: song.bpm.map { String(format: "%.1f", $0) } ?? "—", icon: "metronome")
            MetricCard(title: "Key", value: song.key ?? "—", icon: "music.note")
            MetricCard(title: "Energy", value: song.energy.map { String(format: "%.0f%%", $0 * 100) } ?? "—", icon: "bolt.fill")
            MetricCard(title: "Loudness", value: song.overallLoudnessLufs.map { String(format: "%.1f", $0) } ?? "—", icon: "speaker.wave.3")
            MetricCard(title: "Dynamic Range", value: song.dynamicRangeDb.map { String(format: "%.1f dB", $0) } ?? "—", icon: "waveform.path")
            MetricCard(title: "Danceability", value: song.danceability.map { String(format: "%.0f%%", $0 * 100) } ?? "—", icon: "figure.dance")
        }
    }

    // MARK: - Segments

    private var segmentsSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Segments")
                .font(.headline)

            if isLoadingSegments {
                ProgressView()
            } else if segments.isEmpty {
                Text("No segments available")
                    .foregroundStyle(.secondary)
            } else {
                ForEach(segments) { segment in
                    SegmentRow(segment: segment)
                }
            }
        }
    }

    private func loadSegments() async {
        guard song.analysisStatus == "completed" else { return }
        isLoadingSegments = true
        defer { isLoadingSegments = false }

        do {
            segments = try await APIClient.shared.getSegments(songId: song.id)
        } catch {
            print("Failed to load segments: \(error)")
        }
    }
}

// MARK: - Supporting Views

struct MetricCard: View {
    let title: String
    let value: String
    let icon: String

    var body: some View {
        VStack(spacing: 6) {
            Image(systemName: icon)
                .font(.title2)
                .foregroundStyle(.blue)
            Text(value)
                .font(.headline)
                .fontWeight(.semibold)
            Text(title)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
        .frame(maxWidth: .infinity)
        .padding()
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}

struct StatusBadge: View {
    let status: String

    var body: some View {
        Text(status.capitalized)
            .font(.caption)
            .fontWeight(.medium)
            .padding(.horizontal, 8)
            .padding(.vertical, 4)
            .background(color.opacity(0.15))
            .foregroundStyle(color)
            .clipShape(Capsule())
    }

    private var color: Color {
        switch status {
        case "completed": return .green
        case "processing": return .orange
        case "failed": return .red
        default: return .gray
        }
    }
}

struct SegmentRow: View {
    let segment: SegmentResponse

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(segment.structuralLabel?.capitalized ?? "Segment \(segment.index + 1)")
                    .font(.subheadline)
                    .fontWeight(.medium)

                Spacer()

                Text(formatTime(segment.startSeconds) + " - " + formatTime(segment.endSeconds))
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }

            HStack(spacing: 16) {
                if let key = segment.keyLocal {
                    Label(key, systemImage: "music.note")
                }
                if let energy = segment.energy {
                    Label(String(format: "%.0f%%", energy * 100), systemImage: "bolt.fill")
                }
                if let bass = segment.bassEnergy {
                    Label(String(format: "Bass %.0f%%", bass * 100), systemImage: "speaker.wave.2")
                }
            }
            .font(.caption)
            .foregroundStyle(.secondary)

            // Energy bar
            if let energy = segment.energy {
                GeometryReader { geo in
                    RoundedRectangle(cornerRadius: 2)
                        .fill(.blue.opacity(0.3))
                        .frame(width: geo.size.width * energy, height: 4)
                }
                .frame(height: 4)
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }

    private func formatTime(_ seconds: Double) -> String {
        let min = Int(seconds) / 60
        let sec = Int(seconds) % 60
        return String(format: "%d:%02d", min, sec)
    }
}
