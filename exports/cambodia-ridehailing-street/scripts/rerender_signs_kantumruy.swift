import AppKit
import CoreGraphics
import CoreText

let baseDir = "/Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street"
let outDir = "\(baseDir)/textures"
let fontDir = "\(baseDir)/fonts"

// Auto-register any KantumruyPro .ttf/.otf placed in exports/.../fonts/
var kantumruyLoadedName: String? = nil
if let items = try? FileManager.default.contentsOfDirectory(atPath: fontDir) {
    for fn in items.sorted() where fn.lowercased().contains("kantumruy") && (fn.lowercased().hasSuffix(".ttf") || fn.lowercased().hasSuffix(".otf")) {
        let url = URL(fileURLWithPath: "\(fontDir)/\(fn)") as CFURL
        CTFontManagerRegisterFontsForURL(url, .process, nil)
        if let descs = CTFontManagerCreateFontDescriptorsFromURL(url) as? [CTFontDescriptor],
           let first = descs.first,
           let psName = CTFontDescriptorCopyAttribute(first, kCTFontNameAttribute) as? String {
            if fn.lowercased().contains("bold") || kantumruyLoadedName == nil {
                kantumruyLoadedName = psName
            }
        }
    }
}

func khmerFont(size: CGFloat) -> (NSFont, Bool) {
    if let kName = kantumruyLoadedName, let f = NSFont(name: kName, size: size) {
        return (f, true)
    }
    if let f = NSFont(name: "KantumruyPro-Bold", size: size) ?? NSFont(name: "KantumruyPro-SemiBold", size: size) ?? NSFont(name: "KantumruyPro-Regular", size: size) {
        return (f, true)
    }
    // Clean geometric sans-serif Khmer fallback with bold stroke emulation
    return (NSFont(name: "KhmerSangamMN", size: size) ?? NSFont.boldSystemFont(ofSize: size), false)
}

func saveImage(_ img: NSImage, to path: String) {
    guard let tiff = img.tiffRepresentation,
          let rep = NSBitmapImageRep(data: tiff),
          let png = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode \(path)")
    }
    try! png.write(to: URL(fileURLWithPath: path))
    print("Saved \(path)")
}

func makeCanvas(width: Int, height: Int, draw: (CGContext, CGRect) -> Void) -> NSImage {
    let size = NSSize(width: width, height: height)
    let img = NSImage(size: size)
    img.lockFocus()
    guard let ctx = NSGraphicsContext.current?.cgContext else { fatalError("No CGContext") }
    draw(ctx, CGRect(x: 0, y: 0, width: width, height: height))
    img.unlockFocus()
    return img
}

func drawCenteredText(_ text: String, in rect: CGRect, font: NSFont, color: NSColor, fakeBold: Bool = false) {
    let style = NSMutableParagraphStyle()
    style.alignment = .center
    var attrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: color,
        .paragraphStyle: style
    ]
    if fakeBold {
        attrs[.strokeColor] = color
        attrs[.strokeWidth] = -3.4
    }
    let str = NSAttributedString(string: text, attributes: attrs)
    let textSize = str.size()
    let y = rect.origin.y + (rect.height - textSize.height) / 2.0
    str.draw(in: CGRect(x: rect.origin.x, y: y, width: rect.width, height: textSize.height + 12))
}

let (_, hasRealKantumruy) = khmerFont(size: 80)
print("Using real Kantumruy Pro:", hasRealKantumruy)

// 1. Bai Srob Sign
let baiSrob = makeCanvas(width: 1024, height: 384) { ctx, r in
    NSColor(calibratedRed: 0.72, green: 0.14, blue: 0.12, alpha: 1.0).setFill()
    ctx.fill(r)
    NSColor(calibratedRed: 0.96, green: 0.80, blue: 0.30, alpha: 1.0).setStroke()
    ctx.setLineWidth(14)
    ctx.stroke(r.insetBy(dx: 18, dy: 18))
    let (khTitle, isReal) = khmerFont(size: 88)
    let (khSub, _) = khmerFont(size: 46)
    drawCenteredText("បាយស្រូប • បាយសាច់ជ្រូក", in: CGRect(x: 30, y: 155, width: r.width - 60, height: 150), font: khTitle, color: NSColor(calibratedRed: 1.0, green: 0.95, blue: 0.80, alpha: 1.0), fakeBold: !isReal)
    drawCenteredText("អាហារពេលព្រឹក • ឆ្ងាញ់ពិសា", in: CGRect(x: 30, y: 55, width: r.width - 60, height: 85), font: khSub, color: NSColor(calibratedRed: 0.98, green: 0.84, blue: 0.38, alpha: 1.0), fakeBold: !isReal)
}
saveImage(baiSrob, to: "\(outDir)/sign_bai_srob.png")

// 2. Coffee Stall Sign
let coffeeSign = makeCanvas(width: 1024, height: 384) { ctx, r in
    NSColor(calibratedRed: 0.24, green: 0.14, blue: 0.09, alpha: 1.0).setFill()
    ctx.fill(r)
    NSColor(calibratedRed: 0.86, green: 0.68, blue: 0.44, alpha: 1.0).setStroke()
    ctx.setLineWidth(12)
    ctx.stroke(r.insetBy(dx: 16, dy: 16))
    let (khTitle, isReal) = khmerFont(size: 84)
    let enSub = NSFont.boldSystemFont(ofSize: 42)
    drawCenteredText("កាហ្វេទឹកដោះគោទឹកកក", in: CGRect(x: 30, y: 155, width: r.width - 60, height: 145), font: khTitle, color: NSColor(calibratedRed: 0.98, green: 0.94, blue: 0.86, alpha: 1.0), fakeBold: !isReal)
    drawCenteredText("ICED COFFEE  •  TEA  •  TAKE AWAY", in: CGRect(x: 30, y: 55, width: r.width - 60, height: 80), font: enSub, color: NSColor(calibratedRed: 0.88, green: 0.70, blue: 0.44, alpha: 1.0))
}
saveImage(coffeeSign, to: "\(outDir)/sign_coffee_stall.png")

// 3. Repair Shop Sign
let repairSign = makeCanvas(width: 1280, height: 384) { ctx, r in
    NSColor(calibratedRed: 0.10, green: 0.22, blue: 0.42, alpha: 1.0).setFill()
    ctx.fill(r)
    NSColor(calibratedRed: 0.96, green: 0.78, blue: 0.14, alpha: 1.0).setFill()
    ctx.fill(CGRect(x: 0, y: 0, width: r.width, height: 92))
    let (khTitle, isReal) = khmerFont(size: 82)
    let (khSub, _) = khmerFont(size: 42)
    drawCenteredText("ជាងជួសជុលកង់បី និងម៉ូតូ", in: CGRect(x: 30, y: 145, width: r.width - 60, height: 170), font: khTitle, color: .white, fakeBold: !isReal)
    drawCenteredText("ប្តូរប្រេងម៉ាស៊ីន • ប៉ះកង់ • ជួសជុលម៉ាស៊ីនគ្រប់ប្រភេទ", in: CGRect(x: 30, y: 8, width: r.width - 60, height: 76), font: khSub, color: NSColor(calibratedRed: 0.08, green: 0.16, blue: 0.30, alpha: 1.0), fakeBold: !isReal)
}
saveImage(repairSign, to: "\(outDir)/sign_repair_shop.png")

// 4. Canadia Bank Sign (with exact 45-degree diagonal concave coin hole + bold Khmer)
let canadiaSign = makeCanvas(width: 1440, height: 460) { ctx, r in
    NSColor(calibratedRed: 0.695, green: 0.115, blue: 0.145, alpha: 1.0).setFill()
    ctx.fill(r)
    let c = CGPoint(x: 245, y: 230)
    let gold = NSColor(calibratedRed: 0.94, green: 0.78, blue: 0.22, alpha: 1.0)
    ctx.setStrokeColor(gold.cgColor)
    for (rad, w): (CGFloat, CGFloat) in [(164, 14), (138, 10), (116, 8)] {
        ctx.setLineWidth(w)
        ctx.strokeEllipse(in: CGRect(x: c.x - rad, y: c.y - rad, width: rad * 2, height: rad * 2))
    }
    // 45-degree rotated concave square matching Canadia Bank logo
    let d: CGFloat = 78
    let pTR = CGPoint(x: c.x + d, y: c.y + d)
    let pBR = CGPoint(x: c.x + d, y: c.y - d)
    let pBL = CGPoint(x: c.x - d, y: c.y - d)
    let pTL = CGPoint(x: c.x - d, y: c.y + d)
    let pull: CGFloat = 46
    let path = CGMutablePath()
    path.move(to: pTR)
    path.addQuadCurve(to: pBR, control: CGPoint(x: c.x + pull, y: c.y))
    path.addQuadCurve(to: pBL, control: CGPoint(x: c.x, y: c.y - pull))
    path.addQuadCurve(to: pTL, control: CGPoint(x: c.x - pull, y: c.y))
    path.addQuadCurve(to: pTR, control: CGPoint(x: c.x, y: c.y + pull))
    ctx.setLineWidth(12)
    ctx.addPath(path)
    ctx.strokePath()

    let textX: CGFloat = 460
    let textW: CGFloat = 930
    let (khFont, isReal) = khmerFont(size: 92)
    let zhFont = NSFont(name: "Songti SC", size: 78) ?? NSFont.systemFont(ofSize: 78)
    let enFont = NSFont(name: "TimesNewRomanPS-BoldMT", size: 94) ?? NSFont.boldSystemFont(ofSize: 94)

    drawCenteredText("ធនាគារ កាណាឌីយ៉ា", in: CGRect(x: textX, y: 270, width: textW, height: 135), font: khFont, color: .white, fakeBold: !isReal)
    drawCenteredText("加   華   銀   行", in: CGRect(x: textX, y: 165, width: textW, height: 100), font: zhFont, color: .white)
    drawCenteredText("CANADIA BANK", in: CGRect(x: textX, y: 52, width: textW, height: 110), font: enFont, color: .white)
}
saveImage(canadiaSign, to: "\(outDir)/sign_canadia_bank.png")
