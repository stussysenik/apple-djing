import SwiftUI

struct LibraryView: View {
    @StateObject private var musicKit = MusicKitService()
    @StateObject private var analysis = AnalysisService()
    @State private var searchText = ""
    @State private var showAnalyzed = false
    @State private var activeJobId: String?
    @State private var showProgress = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                // Toggle between Apple Music library and analyzed songs
                Picker("View", selection: $showAnalyzed) {
                    Text("Apple Music").tag(false)
                    Text("Analyzed").tag(true)
                }
                .pickerStyle(.segmented)
                .padding()

                if showAnalyzed {
                    analyzedSongsList
                } else {
                    appleMusicList
                }
            }
            .navigationTitle("Library")
            .searchable(text: $searchText, prompt: "Search songs...")
            .onChange(of: searchText) {
                Task {
                    if searchText.isEmpty {
                        await musicKit.loadLibrary()
                    } else {
                        await musicKit.searchLibrary(query: searchText)
                    }
                }
            }
            .sheet(isPresented: $showProgress) {
                if let jobId = activeJobId {
                    AnalysisProgressView(jobId: jobId)
                }
            }
            .task {
                await musicKit.requestAuthorization()
                if musicKit.isAuthorized {
                    await musicKit.loadLibrary()
                }
                await analysis.loadAnalyzedSongs()
            }
        }
    }

    // MARK: - Apple Music Library

    private var appleMusicList: some View {
        Group {
            if !musicKit.isAuthorized {
                ContentUnavailableView(
                    "Apple Music Access Required",
                    systemImage: "music.note",
                    description: Text("Grant access to browse your library")
                )
            } else if musicKit.isLoading {
                ProgressView("Loading library...")
            } else {
                List(musicKit.librarySongs) { song in
                    HStack {
                        VStack(alignment: .leading) {
                            Text(song.title)
                                .font(.headline)
                            Text(song.artist)
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                        }

                        Spacer()

                        Text(song.formattedDuration)
                            .font(.caption)
                            .foregroundStyle(.secondary)

                        Button {
                            Task { await analyzeSong(song) }
                        } label: {
                            Image(systemName: "waveform.badge.plus")
                                .foregroundStyle(.blue)
                        }
                        .buttonStyle(.borderless)
                    }
                }
            }
        }
    }

    // MARK: - Analyzed Songs

    private var analyzedSongsList: some View {
        Group {
            if analysis.isLoading {
                ProgressView("Loading...")
            } else if analysis.analyzedSongs.isEmpty {
                ContentUnavailableView(
                    "No Analyzed Songs",
                    systemImage: "waveform",
                    description: Text("Select songs from Apple Music to analyze")
                )
            } else {
                List(analysis.analyzedSongs) { song in
                    NavigationLink(destination: SongDetailView(song: song)) {
                        SongRow(song: song)
                    }
                }
            }
        }
    }

    // MARK: - Actions

    private func analyzeSong(_ song: MusicKitSong) async {
        do {
            let jobId = try await analysis.analyzeSong(
                title: song.title,
                artist: song.artist,
                appleMusicId: song.id
            )
            activeJobId = jobId
            showProgress = true
        } catch {
            print("Analysis request failed: \(error)")
        }
    }
}

// MARK: - Song Row

struct SongRow: View {
    let song: SongResponse

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(song.title)
                .font(.headline)
            Text(song.artist ?? "Unknown Artist")
                .font(.subheadline)
                .foregroundStyle(.secondary)

            if song.analysisStatus == "completed" {
                HStack(spacing: 12) {
                    if let bpm = song.bpm {
                        Label(String(format: "%.0f BPM", bpm), systemImage: "metronome")
                    }
                    if let key = song.key {
                        Label(key, systemImage: "music.note")
                    }
                    if let energy = song.energy {
                        Label(String(format: "%.0f%%", energy * 100), systemImage: "bolt.fill")
                    }
                }
                .font(.caption)
                .foregroundStyle(.blue)
            } else {
                Text(song.analysisStatus)
                    .font(.caption)
                    .foregroundStyle(.orange)
            }
        }
        .padding(.vertical, 2)
    }
}

#Preview {
    LibraryView()
}
