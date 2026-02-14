import Foundation

/// HTTP client for communicating with the FastAPI backend.
class APIClient {
    static let shared = APIClient()

    // TODO: Set to your Railway/Render URL in production
    private let baseURL: String

    private let session: URLSession
    private let decoder: JSONDecoder

    init(baseURL: String = ProcessInfo.processInfo.environment["BACKEND_URL"] ?? "http://localhost:8080") {
        self.baseURL = baseURL
        self.session = URLSession.shared
        self.decoder = JSONDecoder()
        self.decoder.keyDecodingStrategy = .convertFromSnakeCase
    }

    // MARK: - Songs

    func createSong(request: CreateSongRequest) async throws -> CreateSongResponse {
        return try await post("/api/songs", body: request)
    }

    func listSongs() async throws -> SongListResponse {
        return try await get("/api/songs")
    }

    func getSong(id: String) async throws -> SongResponse {
        return try await get("/api/songs/\(id)")
    }

    func getSegments(songId: String) async throws -> [SegmentResponse] {
        return try await get("/api/songs/\(songId)/segments")
    }

    func deleteSong(id: String) async throws {
        let _: EmptyResponse = try await delete("/api/songs/\(id)")
    }

    // MARK: - HTTP Methods

    private func get<T: Decodable>(_ path: String) async throws -> T {
        let url = URL(string: "\(baseURL)\(path)")!
        let (data, response) = try await session.data(from: url)
        try validateResponse(response)
        return try decoder.decode(T.self, from: data)
    }

    private func post<T: Decodable, B: Encodable>(_ path: String, body: B) async throws -> T {
        let url = URL(string: "\(baseURL)\(path)")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        request.httpBody = try encoder.encode(body)

        let (data, response) = try await session.data(for: request)
        try validateResponse(response)
        return try decoder.decode(T.self, from: data)
    }

    private func delete<T: Decodable>(_ path: String) async throws -> T {
        let url = URL(string: "\(baseURL)\(path)")!
        var request = URLRequest(url: url)
        request.httpMethod = "DELETE"

        let (data, response) = try await session.data(for: request)
        try validateResponse(response)
        return try decoder.decode(T.self, from: data)
    }

    private func validateResponse(_ response: URLResponse) throws {
        guard let http = response as? HTTPURLResponse else {
            throw APIError.invalidResponse
        }
        guard (200...299).contains(http.statusCode) else {
            throw APIError.httpError(statusCode: http.statusCode)
        }
    }
}

enum APIError: Error, LocalizedError {
    case invalidResponse
    case httpError(statusCode: Int)

    var errorDescription: String? {
        switch self {
        case .invalidResponse:
            return "Invalid server response"
        case .httpError(let code):
            return "HTTP error: \(code)"
        }
    }
}

struct EmptyResponse: Decodable {}
