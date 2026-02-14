import Foundation

// MARK: - API Request Models

struct CreateSongRequest: Encodable {
    var youtubeUrl: String?
    var title: String?
    var artist: String?
    var appleMusicId: String?
}

// MARK: - API Response Models

struct CreateSongResponse: Decodable {
    let songId: String?
    let jobId: String
    let status: String
}

struct SongListResponse: Decodable {
    let songs: [SongResponse]
    let total: Int
}

struct SongResponse: Decodable, Identifiable {
    let id: String
    let youtubeUrl: String?
    let youtubeId: String?
    let appleMusicId: String?
    let title: String
    let artist: String?
    let album: String?
    let durationSeconds: Double?
    let analysisStatus: String
    let analyzedAt: String?

    // Analysis results
    let bpm: Double?
    let bpmConfidence: Double?
    let key: String?
    let keyConfidence: Double?
    let energy: Double?
    let danceability: Double?
    let valence: Double?
    let overallLoudnessLufs: Double?
    let dynamicRangeDb: Double?
    let genreTags: [String]?
    let moodTags: [String]?
}

struct SegmentResponse: Decodable, Identifiable {
    let id: String
    let song: String
    let index: Int
    let startSeconds: Double
    let endSeconds: Double
    let durationSeconds: Double

    let bpmLocal: Double?
    let keyLocal: String?
    let energy: Double?
    let bassEnergy: Double?
    let midEnergy: Double?
    let highEnergy: Double?
    let brightness: Double?
    let warmth: Double?
    let onsetDensity: Double?
    let structuralLabel: String?
}
