// cutout <in folder of jpg/png> <out folder> [fg] : removes the background with Apple's on-device person (or foreground) mask; writes PNG with alpha
import Vision; import CoreImage; import Foundation; import ImageIO; import UniformTypeIdentifiers
let a=CommandLine.arguments, inD=URL(fileURLWithPath:a[1]), out=URL(fileURLWithPath:a[2]), fg=a.count>3
try! FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
let fs=try! FileManager.default.contentsOfDirectory(at:inD,includingPropertiesForKeys:nil).filter{["jpg","png"].contains($0.pathExtension)}.sorted{$0.path<$1.path}
let q=OperationQueue(); q.maxConcurrentOperationCount=5
for f in fs { q.addOperation { autoreleasepool {
  let ctx=CIContext(); guard let img=CIImage(contentsOf:f) else {return}; let h=VNImageRequestHandler(ciImage:img); var m:CIImage?
  let c=VNDetectHumanRectanglesRequest(); c.upperBodyOnly=true; try? h.perform([c]); let big=(c.results ?? []).map{$0.boundingBox.width*$0.boundingBox.height}; let top=big.max() ?? 0; print("people",f.deletingPathExtension().lastPathComponent,big.filter{$0>top*0.35}.count)
  if fg { let r=VNGenerateForegroundInstanceMaskRequest(); try? h.perform([r]); if let o=r.results?.first, let b=try? o.generateScaledMaskForImage(forInstances:o.allInstances,from:h){ m=CIImage(cvPixelBuffer:b) } }
  else { let r=VNGeneratePersonSegmentationRequest(); r.qualityLevel = .accurate; r.outputPixelFormat=kCVPixelFormatType_OneComponent8; try? h.perform([r]); if let b=r.results?.first?.pixelBuffer { m=CIImage(cvPixelBuffer:b) } }
  guard var mask=m else {print("no mask",f.lastPathComponent);return}
  mask=mask.transformed(by:CGAffineTransform(scaleX:img.extent.width/mask.extent.width,y:img.extent.height/mask.extent.height))
  let r=img.applyingFilter("CIBlendWithMask",parameters:["inputBackgroundImage":CIImage.empty(),"inputMaskImage":mask]).cropped(to:img.extent)
  let u=out.appendingPathComponent(f.deletingPathExtension().lastPathComponent+".png")
  try? ctx.writePNGRepresentation(of:r,to:u,format:.RGBA8,colorSpace:CGColorSpace(name:CGColorSpace.sRGB)!)
}}}
q.waitUntilAllOperationsAreFinished()
