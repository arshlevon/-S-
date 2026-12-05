// Renders SHARiT's 1000x500 splash: the SHARiT logo (release/ios/branding/SHARiT_logo.svg) on black.
// The logo file is 1000x500 with a transparent background and is drawn as it is, so the splash always
// matches the logo. Run from the repository root:
//   swift release/ios/tools/make_splash.swift release/ios/branding/SHARiT_logo.svg release/datafiles/splash.png
import AppKit

let args = CommandLine.arguments
let (logoPath, outPath) = (args[1], args[2])
let W = 1000, H = 500
let cs = CGColorSpace(name: CGColorSpace.sRGB)!
let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
ctx.setFillColor(CGColor(colorSpace: cs, components: [0, 0, 0, 1])!)
ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))

let logo = NSImage(contentsOfFile: logoPath)!
NSGraphicsContext.current = NSGraphicsContext(cgContext: ctx, flipped: false)
logo.draw(in: CGRect(x: 0, y: 0, width: W, height: H))
NSGraphicsContext.current = nil

let rep = NSBitmapImageRep(cgImage: ctx.makeImage()!)
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: outPath))
print("wrote", outPath)
