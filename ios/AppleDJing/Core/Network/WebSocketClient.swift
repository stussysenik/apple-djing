import Foundation

/// WebSocket client for real-time analysis progress updates.
class WebSocketClient: ObservableObject {
    @Published var stage: String = "waiting"
    @Published var progress: Double = 0.0
    @Published var isComplete: Bool = false
    @Published var error: String?
    @Published var songId: String?

    private var webSocketTask: URLSessionWebSocketTask?
    private let baseURL: String

    init(baseURL: String = ProcessInfo.processInfo.environment["BACKEND_URL"] ?? "http://localhost:8080") {
        self.baseURL = baseURL
            .replacingOccurrences(of: "https://", with: "wss://")
            .replacingOccurrences(of: "http://", with: "ws://")
    }

    func connect(jobId: String) {
        let url = URL(string: "\(baseURL)/ws/analysis/\(jobId)")!
        webSocketTask = URLSession.shared.webSocketTask(with: url)
        webSocketTask?.resume()
        receiveMessage()
    }

    func disconnect() {
        webSocketTask?.cancel(with: .normalClosure, reason: nil)
        webSocketTask = nil
    }

    private func receiveMessage() {
        webSocketTask?.receive { [weak self] result in
            switch result {
            case .success(let message):
                switch message {
                case .string(let text):
                    self?.handleMessage(text)
                case .data(let data):
                    if let text = String(data: data, encoding: .utf8) {
                        self?.handleMessage(text)
                    }
                @unknown default:
                    break
                }
                // Continue listening
                self?.receiveMessage()

            case .failure(let error):
                DispatchQueue.main.async {
                    self?.error = error.localizedDescription
                }
            }
        }
    }

    private func handleMessage(_ text: String) {
        guard let data = text.data(using: .utf8),
              let msg = try? JSONDecoder().decode(ProgressMessage.self, from: data)
        else { return }

        DispatchQueue.main.async { [weak self] in
            self?.stage = msg.stage
            self?.progress = msg.progress

            if msg.stage == "completed" {
                self?.isComplete = true
                self?.songId = msg.songId
            } else if msg.stage == "error" {
                self?.error = msg.error
            }
        }
    }
}

struct ProgressMessage: Decodable {
    let stage: String
    let progress: Double
    let jobId: String
    let songId: String?
    let error: String?

    enum CodingKeys: String, CodingKey {
        case stage, progress, error
        case jobId = "job_id"
        case songId = "song_id"
    }
}
