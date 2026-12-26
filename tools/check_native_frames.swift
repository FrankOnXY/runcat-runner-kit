import Foundation
import ImageIO

let inputs = CommandLine.arguments
guard inputs.count == 3 else {
    fatalError("Usage: swift tools/check_native_frames.swift <frame-directory> <preview.png>")
}

let frameDirectory = URL(fileURLWithPath: inputs[1], isDirectory: true)
let previewURL = URL(fileURLWithPath: inputs[2])
let expectedCount = 24

guard let preview = CGImageSourceCreateWithURL(previewURL as CFURL, nil),
      CGImageSourceGetCount(preview) == expectedCount else {
    fatalError("ImageIO expected a 24-frame APNG preview.")
}

for index in 0..<expectedCount {
    let filename = "lens-monk-run-frame-\(index).png"
    let url = frameDirectory.appendingPathComponent(filename)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let frame = CGImageSourceCreateImageAtIndex(source, 0, nil),
          let previewFrame = CGImageSourceCreateImageAtIndex(preview, index, nil),
          frame.height == 36, frame.width == 36,
          previewFrame.height == frame.height, previewFrame.width == frame.width,
          let properties = CGImageSourceCopyPropertiesAtIndex(preview, index, nil) as? [String: Any],
          let png = properties[kCGImagePropertyPNGDictionary as String] as? [String: Any],
          let delay = png[kCGImagePropertyAPNGUnclampedDelayTime as String] as? Double,
          abs(delay - 0.032) < 0.0001 else {
        fatalError("ImageIO could not verify the frame, size or timing for \(filename).")
    }
}
print("ImageIO decoded all 24 source and APNG frames at 36×36 px, 32 ms per frame.")
