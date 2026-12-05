// Run on macOS: swift water_display.swift [ /dev/cu.usbmodem... ]
// Close Arduino Serial Monitor first. Esc quits; --demo cycles simulated states.
import AppKit
import AVFoundation
import Darwin

enum Display: Equatable {
    case waiting, lost, dirty, clean, unknown

    // Accept live telemetry only; ignore startup and diagnostic lines.
    init?(fields: [String]) {
        guard (6...7).contains(fields.count), fields[0].hasPrefix("Temp: "),
              fields[1].hasPrefix("TDS: "), fields[2].hasPrefix("Turbidity: "),
              fields[4].hasPrefix("Dirty: "), fields[5].hasPrefix("Clean: ")
        else { return nil }
        switch fields[3] {
        case "BAD": self = .dirty
        case "GOOD": self = .clean
        case "UNKNOWN", "UNKNOWN/GOOD", "UNKNOWN/BAD": self = .unknown
        default: return nil
        }
    }

    // Map firmware status to the routing message and colors.
    var appearance: (String, NSColor, NSColor) {
        switch self {
        case .dirty: return ("DIRECT WATER TO RETENTION POND", .init(srgbRed: 0.72, green: 0.04, blue: 0.08, alpha: 1), .white)
        case .clean: return ("DIRECT WATER TO NORMAL DRAINAGE ROUTE", .init(srgbRed: 0.02, green: 0.40, blue: 0.22, alpha: 1), .white)
        case .unknown: return ("UNKNOWN, DIRECT TO NORMAL DRAINAGE ROUTE", .init(srgbRed: 1, green: 0.83, blue: 0.20, alpha: 1), .black)
        case .waiting: return ("WAITING FOR ARDUINO", .darkGray, .white)
        case .lost: return ("CONNECTION LOST", .darkGray, .white)
        }
    }
}

struct SensorReadings {
    let temperature: Double?
    let tds: Double?
    let turbidity: Double?

    init(fields: [String]) {
        // Read the numeric token after each field label.
        func reading(_ index: Int) -> Double? {
            guard fields.indices.contains(index),
                  let token = fields[index].split(separator: " ").dropFirst().first,
                  let value = Double(token), value.isFinite else { return nil }
            return value
        }
        temperature = reading(0)
        tds = reading(1)
        turbidity = reading(2)
    }

    // Format valid readings and omit turbidity in no-turbidity mode.
    func summary(showTurbidity: Bool) -> String {
        func value(_ number: Double?, _ unit: String) -> String {
            number.map { String(format: "%.1f", $0) + " " + unit } ?? "UNKNOWN"
        }
        var lines = [
            "Temperature: " + value(temperature, "°C"),
            "Total dissolved solids (TDS): " + value(tds, "ppm"),
        ]
        if showTurbidity { lines.append("Turbidity: " + value(turbidity, "NTU")) }
        return lines.joined(separator: "\n")
    }
}

// Split each serial line once for status and sensor parsing.
struct Telemetry {
    let status: Display
    let readings: SensorReadings
    let turbidityEnabled: Bool?

    init?(line: String) {
        let fields = line.components(separatedBy: " | ")
        guard let status = Display(fields: fields) else { return nil }
        self.status = status
        readings = SensorReadings(fields: fields)
        switch fields.last {
        case "Mode: T": turbidityEnabled = true
        case "Mode: N": turbidityEnabled = false
        default: turbidityEnabled = nil
        }
    }
}

// Check serial parsing and display formatting without opening a window.
func runSelfTests() {
    let cases: [(String, Display)] = [
        ("GOOD", .clean), ("BAD", .dirty), ("UNKNOWN", .unknown),
        ("UNKNOWN/GOOD", .unknown), ("UNKNOWN/BAD", .unknown)
    ]
    for (status, expected) in cases {
        precondition(Telemetry(line: "Temp: 20 C | TDS: 250 ppm | Turbidity: 10 NTU (4.1 V) | \(status) | Dirty: 90 deg | Clean: 0 deg")?.status == expected)
    }
    precondition(Telemetry(line: "Startup gate commands | Dirty: 90 deg | Clean: 0 deg")?.status == nil)
    let packet = "Temp: 20 C | TDS: 250 ppm | Turbidity: 10 NTU | GOOD | Dirty: OFF | Clean: ON"
    precondition(Telemetry(line: packet + " | Mode: T")?.turbidityEnabled == true)
    precondition(Telemetry(line: packet + " | Mode: N")?.turbidityEnabled == false)
    let readings = SensorReadings(fields: "Temp: 20 C | TDS: 250 ppm | Turbidity: 10 NTU (4.1 V)".components(separatedBy: " | "))
    precondition(readings.temperature == 20 && readings.tds == 250 && readings.turbidity == 10)
    precondition(readings.summary(showTurbidity: true).contains("Total dissolved solids (TDS): 250.0 ppm"))
    precondition(readings.summary(showTurbidity: true).contains("Turbidity: 10.0 NTU"))
    precondition(!readings.summary(showTurbidity: false).contains("Turbidity"))
    let unknown = SensorReadings(fields: "Temp: UNKNOWN C | TDS: UNKNOWN ppm | Turbidity: UNKNOWN NTU".components(separatedBy: " | "))
    precondition(unknown.temperature == nil && unknown.tds == nil && unknown.turbidity == nil)
    print("Status, sensor parsing, TDS units, and display mode tests passed.")
}

final class Screen: NSWindow {
    override var canBecomeKey: Bool { true }
    override func keyDown(with event: NSEvent) {
        if event.keyCode == 53 { NSApp.terminate(nil) }
        else { super.keyDown(with: event) }
    }
}

final class Monitor: NSObject {
    private let playButton = NSButton(title: "Play audio", target: nil, action: nil)
    private var audioPlayer: AVAudioPlayer?

    @objc private func toggleAudio(_ sender: NSButton) {
        guard let audioPlayer else { return }
        if audioPlayer.isPlaying {
            audioPlayer.pause()
        } else {
            audioPlayer.play()
        }
        updateAudioButton()
    }

    private func updateAudioButton() {
        let title = audioPlayer?.isPlaying == true ? "Pause audio" : "Play audio"
        if playButton.title != title { playButton.title = title }
    }
    let window: Screen
    let label = NSTextField(wrappingLabelWithString: "")
    let readingsLabel = NSTextField(wrappingLabelWithString: "")
    let argument = CommandLine.arguments.dropFirst().first { $0 != "--no-turbidity" }
    var showTurbidity = !CommandLine.arguments.dropFirst().contains("--no-turbidity")
    private var confirmedMode: Bool?
    private var nextModeWrite: TimeInterval = 0
    var state: Display?

    @objc private func toggleTurbidity(_ sender: NSButton) {
        showTurbidity = sender.state == .on
        confirmedMode = nil
        nextModeWrite = 0
        if argument != "--demo" {
            show(fd >= 0 ? .waiting : .lost)
        }
    }
    var fd: Int32 = -1
    var buffer = Data()
    var lastReading: TimeInterval?
    var retryAt: TimeInterval = 0
    var demoStart = ProcessInfo.processInfo.systemUptime

    override init() {
        // Size the fullscreen window and text to the active display.
        let frame = NSScreen.main?.frame ?? NSRect(x: 0, y: 0, width: 1000, height: 700)
        window = Screen(contentRect: frame, styleMask: .borderless, backing: .buffered, defer: false)
        super.init()
        window.level = NSWindow.Level(rawValue: NSWindow.Level.mainMenu.rawValue + 1)
        label.alignment = .center
        label.maximumNumberOfLines = 0
        label.font = .systemFont(ofSize: min(frame.width / 16, frame.height / 6), weight: .heavy)
        label.translatesAutoresizingMaskIntoConstraints = false
        readingsLabel.alignment = .center
        readingsLabel.maximumNumberOfLines = 0
        readingsLabel.font = .monospacedDigitSystemFont(ofSize: min(frame.width / 44, frame.height / 19), weight: .medium)
        readingsLabel.translatesAutoresizingMaskIntoConstraints = false
        let content = window.contentView!
        content.addSubview(label)
        content.addSubview(readingsLabel)
        NSLayoutConstraint.activate([
            label.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            label.centerYAnchor.constraint(equalTo: content.centerYAnchor, constant: 55),
            label.widthAnchor.constraint(equalTo: content.widthAnchor, multiplier: 0.86),
            readingsLabel.topAnchor.constraint(equalTo: label.bottomAnchor, constant: 20),
            readingsLabel.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            readingsLabel.widthAnchor.constraint(equalTo: label.widthAnchor),
        ])
        // The bundled clip starts paused, even in demo mode.
        if let path = ProcessInfo.processInfo.environment["RUNOFF_STARTUP_AUDIO"],
           let player = try? AVAudioPlayer(contentsOf: URL(fileURLWithPath: path)) {
            audioPlayer = player
            playButton.target = self
            playButton.action = #selector(toggleAudio(_:))
            playButton.translatesAutoresizingMaskIntoConstraints = false
            content.addSubview(playButton)
            NSLayoutConstraint.activate([
                playButton.trailingAnchor.constraint(equalTo: content.safeAreaLayoutGuide.trailingAnchor, constant: -24),
                playButton.topAnchor.constraint(equalTo: content.safeAreaLayoutGuide.topAnchor, constant: 24),
            ])
        }
        let modeButton = NSButton(checkboxWithTitle: "Use turbidity", target: self,
                                  action: #selector(toggleTurbidity(_:)))
        modeButton.state = showTurbidity ? .on : .off
        modeButton.bezelColor = .white
        modeButton.translatesAutoresizingMaskIntoConstraints = false
        content.addSubview(modeButton)
        let modeTrailing = playButton.superview == nil
            ? content.safeAreaLayoutGuide.trailingAnchor : playButton.leadingAnchor
        NSLayoutConstraint.activate([
            modeButton.trailingAnchor.constraint(equalTo: modeTrailing, constant: -24),
            modeButton.topAnchor.constraint(equalTo: content.safeAreaLayoutGuide.topAnchor, constant: 24),
        ])
        show(.lost)
        window.makeKeyAndOrderFront(nil)
    }

    func show(_ next: Display) {
        // Clear stale readings on startup and disconnect.
        if next == .waiting || next == .lost { readingsLabel.stringValue = "" }
        guard state != next else { return }
        state = next
        let (message, background, foreground) = next.appearance
        window.backgroundColor = background
        label.textColor = foreground
        readingsLabel.textColor = foreground
        label.stringValue = message
    }

    func connect() {
        // Auto-select only when exactly one USB modem is present.
        let devices = ((try? FileManager.default.contentsOfDirectory(atPath: "/dev")) ?? [])
            .filter { $0.hasPrefix("cu.usbmodem") }.sorted()
        guard let path = argument ?? (devices.count == 1 ? "/dev/" + devices[0] : nil)
        else { return }
        guard path.hasPrefix("/dev/cu.") else { return }
        let candidate = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK)
        guard candidate >= 0 else { return }
        // Use raw serial input at the firmware baud rate.
        var settings = termios()
        guard tcgetattr(candidate, &settings) == 0 else { close(candidate); return }
        cfmakeraw(&settings)
        settings.c_cflag |= tcflag_t(CLOCAL | CREAD)
        guard cfsetspeed(&settings, speed_t(B115200)) == 0,
              tcsetattr(candidate, TCSANOW, &settings) == 0
        else { close(candidate); return }
        tcflush(candidate, TCIFLUSH)
        fd = candidate
        confirmedMode = nil
        nextModeWrite = 0
    }

    func tick() {
        updateAudioButton()
        let now = ProcessInfo.processInfo.systemUptime
        // Cycle through sample states without opening a serial port.
        if argument == "--demo" {
            let states: [Display] = [.dirty, .clean, .unknown, .lost]
            let next = states[Int((now - demoStart) / 3) % states.count]
            show(next)
            if next != .lost {
                let samples = SensorReadings(fields: "Temp: 20.3 C | TDS: 250 ppm | Turbidity: \(next == .dirty ? 45 : 5) NTU".components(separatedBy: " | "))
                readingsLabel.stringValue = samples.summary(showTurbidity: showTurbidity)
            }
            return
        }
        // Rate-limit port discovery while disconnected.
        if fd < 0, now >= retryAt {
            retryAt = now + 1
            connect()
        }
        if fd >= 0 {
            // Retry until a reading confirms the requested mode.
            if confirmedMode != showTurbidity, now >= nextModeWrite {
                var command: UInt8 = showTurbidity ? 84 : 78 // ASCII T or N
                _ = Darwin.write(fd, &command, 1)
                nextModeWrite = now + 0.5
            }
            var bytes = [UInt8](repeating: 0, count: 4096)
            let count = bytes.withUnsafeMutableBytes { Darwin.read(fd, $0.baseAddress!, $0.count) }
            if count > 0 {
                // Keep partial lines until the next read supplies a newline.
                buffer.append(contentsOf: bytes.prefix(count))
                while let end = buffer.firstIndex(of: 10) {
                    let line = String(decoding: buffer[..<end], as: UTF8.self)
                        .trimmingCharacters(in: .whitespacesAndNewlines)
                    buffer.removeSubrange(...end)
                    if let telemetry = Telemetry(line: line) {
                        lastReading = now
                        confirmedMode = telemetry.turbidityEnabled
                        guard confirmedMode == showTurbidity else {
                            show(.waiting)
                            continue
                        }
                        show(telemetry.status)
                        readingsLabel.stringValue = telemetry.readings.summary(showTurbidity: showTurbidity)
                    }
                }
                if buffer.count > 4096 { buffer.removeAll() }
            // Nonblocking reads can return transient errors between packets.
            } else if count < 0, errno != EAGAIN && errno != EWOULDBLOCK && errno != EINTR {
                close(fd)
                fd = -1
                buffer.removeAll()
                if lastReading != nil { show(.lost) }
            }
        }
        // Mark telemetry stale after five seconds without a valid line.
        if let lastReading, now - lastReading >= 5 {
            confirmedMode = nil
            show(.lost)
        }
    }
}

if CommandLine.arguments.dropFirst().first == "--self-test" {
    runSelfTests()
    exit(0)
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let monitor = Monitor()
app.activate(ignoringOtherApps: true)
Timer.scheduledTimer(withTimeInterval: 0.10, repeats: true) { _ in monitor.tick() }
app.run()
