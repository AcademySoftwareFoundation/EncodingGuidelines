// What chroma location macOS (AVFoundation) reports for a video file: the one in the format description it builds
// from the file, and the one attached to the first decoded frame. Safari and QuickTime Player place the chroma
// where this says, so a wrong value here explains a wrong result there.
//
//   swiftc -O -o /tmp/chroma_location_avfoundation tests/chroma_location_avfoundation.swift
//   /tmp/chroma_location_avfoundation sourceimages/chroma_siting_player_chart_420-*.mp4
//
// On macOS 26.6.2, H.264 with chroma_sample_loc_type 2 (topleft) is reported as Center; HEVC with the same value as
// TopLeft. Compare with the bitstream: ffmpeg -i FILE -c copy -bsf:v trace_headers -f null - 2>&1 | grep chroma_sample_loc
import AVFoundation
import CoreVideo
for path in CommandLine.arguments.dropFirst() {
    let asset = AVURLAsset(url: URL(fileURLWithPath: path))
    let sem = DispatchSemaphore(value: 0)
    var tracks: [AVAssetTrack] = []
    Task { tracks = (try? await asset.loadTracks(withMediaType: .video)) ?? []; sem.signal() }
    sem.wait()
    guard let track = tracks.first, let reader = try? AVAssetReader(asset: asset) else { print(path, "no track"); continue }
    // Format description extensions (what the demuxer read from the file)
    let fdsem = DispatchSemaphore(value: 0); var fds: [CMFormatDescription] = []
    Task { fds = (try? await track.load(.formatDescriptions)) ?? []; fdsem.signal() }
    fdsem.wait()
    let ext = fds.first.map { CMFormatDescriptionGetExtensions($0) as? [String: Any] ?? [:] } ?? [:]
    let top = ext[kCVImageBufferChromaLocationTopFieldKey as String] ?? "none"
    let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_420YpCbCr10BiPlanarVideoRange])
    reader.add(out); reader.startReading()
    var att: Any = "no frame"
    if let sb = out.copyNextSampleBuffer(), let pb = CMSampleBufferGetImageBuffer(sb) {
        att = CVBufferCopyAttachment(pb, kCVImageBufferChromaLocationTopFieldKey, nil) ?? "none" as CFString
    }
    print((path as NSString).lastPathComponent, "| format description:", top, "| decoded frame:", att)
}
