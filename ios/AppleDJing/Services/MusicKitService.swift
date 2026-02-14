import MusicKit
import MediaPlayer

/// Service for accessing the user's Apple Music library via MusicKit.
@MainActor
class MusicKitService: ObservableObject {
    @Published var isAuthorized = false
    @Published var librarySongs: [MusicKitSong] = []
    @Published var isLoading = false

    func requestAuthorization() async {
        let status = await MusicAuthorization.request()
        isAuthorized = status == .authorized
    }

    func loadLibrary() async {
        guard isAuthorized else { return }
        isLoading = true
        defer { isLoading = false }

        do {
            var request = MusicLibraryRequest<MusicKit.Song>()
            request.sort(by: \.title)
            let response = try await request.response()

            librarySongs = response.items.map { song in
                MusicKitSong(
                    id: song.id.rawValue,
                    title: song.title,
                    artist: song.artistName,
                    album: song.albumTitle ?? "",
                    duration: song.duration ?? 0
                )
            }
        } catch {
            print("Failed to load library: \(error)")
        }
    }

    func searchLibrary(query: String) async {
        guard isAuthorized else { return }
        isLoading = true
        defer { isLoading = false }

        do {
            var request = MusicLibraryRequest<MusicKit.Song>()
            request.filter(matching: \.title, contains: query)
            let response = try await request.response()

            librarySongs = response.items.map { song in
                MusicKitSong(
                    id: song.id.rawValue,
                    title: song.title,
                    artist: song.artistName,
                    album: song.albumTitle ?? "",
                    duration: song.duration ?? 0
                )
            }
        } catch {
            print("Search failed: \(error)")
        }
    }
}

/// Lightweight model representing a song from the user's Apple Music library.
struct MusicKitSong: Identifiable {
    let id: String
    let title: String
    let artist: String
    let album: String
    let duration: TimeInterval

    var formattedDuration: String {
        let minutes = Int(duration) / 60
        let seconds = Int(duration) % 60
        return String(format: "%d:%02d", minutes, seconds)
    }
}
