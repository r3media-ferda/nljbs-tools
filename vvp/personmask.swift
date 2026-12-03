// personmask <out_dir> <image>...  -> <out_dir>/<stem>.png, 8-bit person mask (white = person), on-device Apple Vision.
import Foundation
import Vision
import CoreImage

let args = CommandLine.arguments
guard args.count >= 3 else { FileHandle.standardError.write("usage: personmask <out_dir> <image>...\n".data(using: .utf8)!); exit(2) }
let outDir = URL(fileURLWithPath: args[1])
let ctx = CIContext()
var failed = 0
for path in args[2...] {
    let url = URL(fileURLWithPath: path)
    let req = VNGeneratePersonSegmentationRequest()
    req.qualityLevel = .accurate
    req.outputPixelFormat = kCVPixelFormatType_OneComponent8
    do {
        try VNImageRequestHandler(url: url, options: [:]).perform([req])
        guard let buf = req.results?.first?.pixelBuffer else { throw NSError(domain: "no mask", code: 1) }
        let out = outDir.appendingPathComponent(url.deletingPathExtension().lastPathComponent + ".png")
        try ctx.writePNGRepresentation(of: CIImage(cvPixelBuffer: buf), to: out, format: .L8,
                                       colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
    } catch { failed += 1; FileHandle.standardError.write("\(path): \(error)\n".data(using: .utf8)!) }
}
exit(failed == 0 ? 0 : 1)
