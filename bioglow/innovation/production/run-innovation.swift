// Run on macOS with swift run-innovation.swift.
// Close Arduino Serial Monitor first. Esc quits; --demo cycles simulated states.
import AppKit
import AVFoundation
import Darwin

enum Display: Equatable {
    case waiting, portBusy, multiplePorts, lost, dirty, clean, unknown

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
        case .portBusy: return ("CANNOT OPEN ARDUINO PORT — CLOSE SERIAL MONITOR", .darkGray, .white)
        case .multiplePorts: return ("MULTIPLE USB PORTS — SELECT THE ARDUINO PORT", .darkGray, .white)
        case .waiting: return ("USB CONNECTED — WAITING FOR SMART DRAIN READINGS", .darkGray, .white)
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
    private let window: Screen
    private let label = NSTextField(wrappingLabelWithString: "")
    private let sketchTitle = NSTextField(labelWithString: "Smart Drain")
    private let readingsLabel = NSTextField(wrappingLabelWithString: "")
    private let options: LaunchOptions
    private let audioURL: URL
    private var showTurbidity: Bool
    private var confirmedMode: Bool?
    private var nextModeWrite: TimeInterval = 0
    private var state: Display?

    @objc private func toggleTurbidity(_ sender: NSButton) {
        showTurbidity = sender.state == .on
        confirmedMode = nil
        nextModeWrite = 0
        if options.mode != .demo {
            show(fd >= 0 ? .waiting : .lost)
        }
    }
    var fd: Int32 = -1
    private var buffer = Data()
    private var lastReading: TimeInterval?
    var retryAt: TimeInterval = 0
    private let demoStart = ProcessInfo.processInfo.systemUptime

    init(options: LaunchOptions, audioURL: URL) {
        self.options = options
        self.audioURL = audioURL
        showTurbidity = options.showTurbidity
        // Size the fullscreen window and text to the active display.
        let frame = NSScreen.main?.frame ?? NSRect(x: 0, y: 0, width: 1000, height: 700)
        window = Screen(contentRect: frame, styleMask: .borderless, backing: .buffered, defer: false)
        super.init()
        window.title = sketchTitle.stringValue
        window.level = NSWindow.Level(rawValue: NSWindow.Level.mainMenu.rawValue + 1)
        let content = window.contentView!
        configureReadouts(in: content, frame: frame)
        configureControls(in: content)
        show(.lost)
        window.makeKeyAndOrderFront(nil)
    }

    private func configureReadouts(in content: NSView, frame: NSRect) {
        label.alignment = .center
        label.maximumNumberOfLines = 0
        label.font = .systemFont(ofSize: min(frame.width / 16, frame.height / 6), weight: .heavy)
        label.translatesAutoresizingMaskIntoConstraints = false
        readingsLabel.alignment = .center
        readingsLabel.maximumNumberOfLines = 0
        readingsLabel.font = .monospacedDigitSystemFont(ofSize: min(frame.width / 44, frame.height / 19), weight: .medium)
        readingsLabel.translatesAutoresizingMaskIntoConstraints = false
        sketchTitle.font = .systemFont(ofSize: 20, weight: .semibold)
        sketchTitle.translatesAutoresizingMaskIntoConstraints = false
        content.addSubview(sketchTitle)
        content.addSubview(label)
        content.addSubview(readingsLabel)
        NSLayoutConstraint.activate([
            sketchTitle.leadingAnchor.constraint(equalTo: content.safeAreaLayoutGuide.leadingAnchor, constant: 24),
            sketchTitle.topAnchor.constraint(equalTo: content.safeAreaLayoutGuide.topAnchor, constant: 24),
            label.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            label.centerYAnchor.constraint(equalTo: content.centerYAnchor, constant: 55),
            label.widthAnchor.constraint(equalTo: content.widthAnchor, multiplier: 0.86),
            readingsLabel.topAnchor.constraint(equalTo: label.bottomAnchor, constant: 20),
            readingsLabel.centerXAnchor.constraint(equalTo: content.centerXAnchor),
            readingsLabel.widthAnchor.constraint(equalTo: label.widthAnchor),
        ])
    }

    private func configureControls(in content: NSView) {
        // The bundled clip starts paused, even in demo mode.
        if let player = try? AVAudioPlayer(contentsOf: audioURL) {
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
    }

    private func show(_ next: Display) {
        // Clear stale readings on startup and disconnect.
        switch next {
        case .waiting, .lost, .portBusy, .multiplePorts: readingsLabel.stringValue = ""
        default: break
        }
        guard state != next else { return }
        state = next
        let (message, background, foreground) = next.appearance
        window.backgroundColor = background
        sketchTitle.textColor = foreground
        label.textColor = foreground
        readingsLabel.textColor = foreground
        label.stringValue = message
    }

    private func connect() {
        // Auto-select only when exactly one USB modem is present.
        let ports = ArduinoUSB.ports()
        guard let path = options.serialPath ?? (ports.count == 1 ? ports[0] : nil) else {
            show(ports.isEmpty ? .lost : .multiplePorts)
            return
        }
        guard path.hasPrefix("/dev/cu.") else { return }
        let candidate = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK)
        guard candidate >= 0 else {
            show(errno == ENOENT || errno == ENXIO ? .lost : .portBusy)
            return
        }
        // Use raw serial input at the firmware baud rate.
        var settings = termios()
        guard tcgetattr(candidate, &settings) == 0 else { close(candidate); show(.portBusy); return }
        cfmakeraw(&settings)
        settings.c_cflag |= tcflag_t(CLOCAL | CREAD)
        guard cfsetspeed(&settings, speed_t(B115200)) == 0,
              tcsetattr(candidate, TCSANOW, &settings) == 0
        else { close(candidate); show(.portBusy); return }
        tcflush(candidate, TCIFLUSH)
        show(.waiting)
        lastReading = nil
        fd = candidate
        confirmedMode = nil
        nextModeWrite = 0
    }

    func tick() {
        updateAudioButton()
        let now = ProcessInfo.processInfo.systemUptime
        if options.mode == .demo {
            advanceDemo(at: now)
            return
        }
        if fd < 0, now >= retryAt {
            retryAt = now + 1
            connect()
        }
        if fd >= 0 {
            var port = pollfd(fd: fd, events: Int16(POLLIN), revents: 0)
            if Darwin.poll(&port, 1, 0) > 0 && port.revents & Int16(POLLHUP | POLLERR | POLLNVAL) != 0 {
                disconnect()
                return
            }
            sendModeIfNeeded(at: now)
            readSerial(at: now)
        }
        if let lastReading, now - lastReading >= 5 {
            show(.waiting)
        }
    }

    private func advanceDemo(at now: TimeInterval) {
        let states: [Display] = [.dirty, .clean, .unknown, .lost]
        let next = states[Int((now - demoStart) / 3) % states.count]
        show(next)
        if next != .lost {
            let fields = ["Temp: 20.3 C", "TDS: 250 ppm", "Turbidity: \(next == .dirty ? 45 : 5) NTU"]
            showReadings(SensorReadings(fields: fields))
        }
    }

    private func sendModeIfNeeded(at now: TimeInterval) {
        guard confirmedMode != showTurbidity, now >= nextModeWrite else { return }
        var command: UInt8 = showTurbidity ? 84 : 78 // ASCII T or N
        _ = Darwin.write(fd, &command, 1)
        nextModeWrite = now + 0.5
    }

    private func disconnect() {
        close(fd)
        fd = -1
        lastReading = nil
        confirmedMode = nil
        buffer.removeAll()
        show(.lost)
    }

    private func readSerial(at now: TimeInterval) {
        var bytes = [UInt8](repeating: 0, count: 4096)
        let count = bytes.withUnsafeMutableBytes { Darwin.read(fd, $0.baseAddress!, $0.count) }
        if count < 0 {
            let readError = errno
            // Nonblocking reads can return transient errors between packets.
            guard readError != EAGAIN, readError != EWOULDBLOCK, readError != EINTR else { return }
            disconnect()
            return
        }
        guard count > 0 else { return }

        // Keep partial lines until the next read supplies a newline.
        buffer.append(contentsOf: bytes.prefix(count))
        while let end = buffer.firstIndex(of: 10) {
            let line = String(decoding: buffer[..<end], as: UTF8.self)
                .trimmingCharacters(in: .whitespacesAndNewlines)
            buffer.removeSubrange(...end)
            if let telemetry = Telemetry(line: line) {
                showTelemetry(telemetry, at: now)
            }
        }
        if buffer.count > 4096 { buffer.removeAll() }
    }

    private func showTelemetry(_ telemetry: Telemetry, at now: TimeInterval) {
        lastReading = now
        confirmedMode = telemetry.turbidityEnabled
        guard confirmedMode == showTurbidity else {
            show(.waiting)
            return
        }
        show(telemetry.status)
        showReadings(telemetry.readings)
    }

    private func showReadings(_ readings: SensorReadings) {
        readingsLabel.stringValue = readings.summary(showTurbidity: showTurbidity)
    }
}


enum LaunchMode {
    case live, verify, displayOnly, demo, selfTest
}

struct LaunchOptions {
    var mode: LaunchMode = .live
    var showTurbidity = true
    var serialPath: String?

    init(_ arguments: [String]) throws {
        var args = ArraySlice(arguments)
        // Accept the older sketch names as initial display settings.
        switch args.first {
        case "innovation_noturbidity.cpp":
            showTurbidity = false
            args.removeFirst()
        case "innovation.py", "innovation.cpp", "innovation_turbidity.cpp":
            args.removeFirst()
        default:
            break
        }

        switch args.first {
        case "--verify": mode = .verify
        case "--display-only": mode = .displayOnly
        case "--demo": mode = .demo
        case "--self-test": mode = .selfTest
        default: break
        }
        if mode != .live { args.removeFirst() }

        for arg in args {
            if (mode == .displayOnly || mode == .demo), arg == "--no-turbidity" {
                showTurbidity = false
            } else if mode == .displayOnly, arg.hasPrefix("/dev/cu."), serialPath == nil {
                serialPath = arg
            } else {
                throw LaunchError(message: "Unknown argument \(arg). Use --verify, --display-only, --demo, or --self-test.")
            }
        }
    }
}

struct LaunchError: Error {
    let message: String
}

enum ArduinoUSB {
    static func ports() -> [String] {
        let devices = (try? FileManager.default.contentsOfDirectory(atPath: "/dev")) ?? []
        return devices.filter { $0.hasPrefix("cu.usbmodem") }.map { "/dev/" + $0 }.sorted()
    }
}

func executable(named name: String) -> URL? {
    let path = ProcessInfo.processInfo.environment["PATH"] ?? ""
    return path.split(separator: ":")
        .map { URL(fileURLWithPath: String($0)).appendingPathComponent(name) }
        .first { FileManager.default.isExecutableFile(atPath: $0.path) }
}

private final class CapturedPipeData {
    private let lock = NSLock()
    private var storage = Data()

    func readToEnd(_ handle: FileHandle, group: DispatchGroup) {
        group.enter()
        DispatchQueue.global(qos: .userInitiated).async {
            let data = handle.readDataToEndOfFile()
            self.lock.lock()
            self.storage = data
            self.lock.unlock()
            group.leave()
        }
    }

    var data: Data {
        lock.lock()
        defer { lock.unlock() }
        return storage
    }
}

@discardableResult
func run(_ executable: URL, _ arguments: [String], capture: Bool = false) throws -> String {
    let process = Process()
    process.executableURL = executable
    process.arguments = arguments

    // Keep stdout and stderr in separate pipes. Arduino CLI's compiler
    // diagnostics are written to stderr, while its library summary is stdout.
    let stdoutPipe = capture ? Pipe() : nil
    let stderrPipe = Pipe()
    process.standardOutput = stdoutPipe
    process.standardError = stderrPipe
    fflush(stdout)
    try process.run()

    let group = DispatchGroup()
    let stdoutData = CapturedPipeData()
    let stderrData = CapturedPipeData()
    if let stdoutPipe {
        stdoutData.readToEnd(stdoutPipe.fileHandleForReading, group: group)
    }
    stderrData.readToEnd(stderrPipe.fileHandleForReading, group: group)
    group.wait()
    process.waitUntilExit()

    let standardOutput = stdoutData.data
    let standardError = stderrData.data
    let result = String(decoding: standardOutput, as: UTF8.self)
    let diagnostic = String(decoding: standardError, as: UTF8.self)
    guard process.terminationStatus == 0 else {
        let detail = [result, diagnostic]
            .map { $0.trimmingCharacters(in: .whitespacesAndNewlines) }
            .filter { !$0.isEmpty }
            .joined(separator: "\n")
        let summary = "\(executable.lastPathComponent) \(arguments.first ?? "") exited with status \(process.terminationStatus)."
        throw LaunchError(message: detail.isEmpty ? summary : summary + "\n" + detail)
    }
    if !capture && !diagnostic.isEmpty {
        FileHandle.standardError.write(standardError)
    }
    return result
}

func hasEntry(_ listing: String, named name: String) -> Bool {
    listing.split(whereSeparator: \.isNewline).contains { row in
        row.split(whereSeparator: \.isWhitespace).first == Substring(name)
    }
}

func ensureArduinoDependencies(cli: URL) throws {
    let core = "arduino:renesas_uno"
    let cores = (try? run(cli, ["core", "list"], capture: true)) ?? ""
    if !hasEntry(cores, named: core) {
        print("Installing Arduino UNO R4 board support...")
        try run(cli, ["core", "update-index"])
        try run(cli, ["core", "install", core])
    }

    let libraries = (try? run(cli, ["lib", "list"], capture: true)) ?? ""
    let missing = ["OneWire", "DallasTemperature"].filter { !hasEntry(libraries, named: $0) }
    if !missing.isEmpty {
        print("Installing Arduino sensor libraries...")
        try run(cli, ["lib", "update-index"])
        try run(cli, ["lib", "install"] + missing)
    }

    if !hasEntry(libraries, named: "GravityTDS") {
        let path = try run(cli, ["config", "get", "directories.user"], capture: true)
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard !path.isEmpty else { throw LaunchError(message: "Arduino CLI did not report a sketchbook folder.") }
        let librariesDirectory = URL(fileURLWithPath: path).appendingPathComponent("libraries")
        let destination = librariesDirectory.appendingPathComponent("GravityTDS")
        if !FileManager.default.fileExists(atPath: destination.appendingPathComponent("GravityTDS.h").path) {
            guard let git = executable(named: "git") else {
                throw LaunchError(message: "Git is required to install GravityTDS.")
            }
            print("Installing DFRobot GravityTDS...")
            try FileManager.default.createDirectory(at: librariesDirectory, withIntermediateDirectories: true)
            try run(git, ["clone", "--depth", "1", "https://github.com/DFRobot/GravityTDS.git", destination.path])
        }
    }
}

func buildFirmware(from project: URL, uploadPort: String?) throws {
    let bundledCLI = URL(fileURLWithPath:
        "/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli")
    let cli = executable(named: "arduino-cli") ?? bundledCLI
    guard FileManager.default.isExecutableFile(atPath: cli.path) else {
        throw LaunchError(message: "Install Arduino IDE in /Applications or put arduino-cli on PATH.")
    }
    guard let python = executable(named: "python3"),
          (try? run(python, ["-c", "import sys; sys.exit(sys.version_info < (3, 10))"])) != nil else {
        throw LaunchError(message: "Install Python 3.10 or newer to translate the sketch.")
    }

    let files = FileManager.default
    let work = files.temporaryDirectory.appendingPathComponent("smart-drain-\(UUID().uuidString)")
    try files.createDirectory(at: work, withIntermediateDirectories: false)
    defer { try? files.removeItem(at: work) }
    let sketch = work.appendingPathComponent("SmartDrain")
    let build = work.appendingPathComponent("build")
    try files.createDirectory(at: sketch, withIntermediateDirectories: false)
    try Data().write(to: sketch.appendingPathComponent("SmartDrain.ino"))

    print("Translating Smart Drain (innovation.py) to Arduino C++...")
    try run(python, [
        project.appendingPathComponent("python_to_arduino.py").path,
        project.appendingPathComponent("innovation.py").path,
        sketch.appendingPathComponent("innovation.cpp").path,
    ])
    try ensureArduinoDependencies(cli: cli)
    let board = "arduino:renesas_uno:unor4wifi"
    print("Compiling Smart Drain...")
    try run(cli, ["compile", "--fqbn", board, "--build-path", build.path, sketch.path])

    if let uploadPort {
        print("Uploading firmware to \(uploadPort)...")
        try run(cli, ["upload", "--fqbn", board, "--port", uploadPort, "--input-dir", build.path, sketch.path])
    }
}

func launch(_ arguments: [String]) throws {
    let options = try LaunchOptions(arguments)
    let project = URL(fileURLWithPath: #filePath).deletingLastPathComponent()

    switch options.mode {
    case .selfTest:
        runSelfTests()
        return
    case .verify:
        try buildFirmware(from: project, uploadPort: nil)
        return
    case .live:
        let ports = ArduinoUSB.ports()
        if ports.count > 1 {
            throw LaunchError(message: "Connect exactly one Arduino UNO R4 WiFi over USB, then retry.")
        }
        if let port = ports.first {
            try buildFirmware(from: project, uploadPort: port)
        } else {
            print("No Arduino detected. Opening the display without uploading.")
        }
    case .displayOnly, .demo:
        break
    }

    let app = NSApplication.shared
    app.setActivationPolicy(.regular)
    let audio = project.appendingPathComponent("purple-rain.mp3")
    let monitor = Monitor(options: options, audioURL: audio)
    app.activate(ignoringOtherApps: true)
    Timer.scheduledTimer(withTimeInterval: 0.10, repeats: true) { _ in monitor.tick() }
    app.run()
}

do {
    try launch(Array(CommandLine.arguments.dropFirst()))
} catch let error as LaunchError {
    fputs(error.message + "\n", stderr)
    exit(1)
} catch {
    fputs(error.localizedDescription + "\n", stderr)
    exit(1)
}
