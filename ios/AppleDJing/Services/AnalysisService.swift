import Foundation

/// Service for triggering and tracking song analysis via the backend.
@MainActor
class AnalysisService: ObservableObject {
    @Published var analyzedSongs: [SongResponse] = []
    @Published var isLoading = false

    private let api = APIClient.shared

    func analyzeSong(title: String, artist: String?, appleMusicId: String?) async throws -> String {
        let request = CreateSongRequest(
            title: title,
            artist: artist,
            appleMusicId: appleMusicId
        )
        let response = try await api.createSong(request: request)
        return response.jobId
    }

    func analyzeSongByURL(_ youtubeURL: String) async throws -> String {
        let request = CreateSongRequest(youtubeUrl: youtubeURL)
        let response = try await api.createSong(request: request)
        return response.jobId
    }

    func loadAnalyzedSongs() async {
        isLoading = true
        defer { isLoading = false }

        do {
            let response = try await api.listSongs()
            analyzedSongs = response.songs
        } catch {
            print("Failed to load songs: \(error)")
        }
    }

    func getSong(id: String) async throws -> SongResponse {
        return try await api.getSong(id: id)
    }

    func getSegments(songId: String) async throws -> [SegmentResponse] {
        return try await api.getSegments(songId: songId)
    }

    func deleteSong(id: String) async throws {
        try await api.deleteSong(id: id)
        analyzedSongs.removeAll { $0.id == id }
    }
}
