// TEMPO offline forward renderer for macOS. Run at repository root after baking
// the Blender cache.
#import <CoreGraphics/CoreGraphics.h>
#import <Foundation/Foundation.h>
#import <ImageIO/ImageIO.h>
#import <Metal/Metal.h>
#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <vector>
static void check(id o, NSError *e) {
  if (!o) {
    NSLog(@"%@", e);
    exit(1);
  }
}
static void save(id<MTLTexture> img, int index, NSString *path) {
  auto w = img.width, h = img.height;
  auto d = [NSMutableData dataWithLength:w * h * 4];
  [img getBytes:d.mutableBytes
      bytesPerRow:w * 4
       fromRegion:MTLRegionMake2D(0, 0, w, h)
      mipmapLevel:0];
  CGColorSpaceRef cs = CGColorSpaceCreateWithName(kCGColorSpaceSRGB);
  CGDataProviderRef prov =
      CGDataProviderCreateWithCFData((__bridge CFDataRef)d);
  CGImageRef im =
      CGImageCreate(w, h, 8, 32, w * 4, cs, kCGImageAlphaNoneSkipLast, prov,
                    NULL, false, kCGRenderingIntentDefault);
  NSString *file = [NSString stringWithFormat:@"%@/%04d.jpg", path, index];
  NSURL *url = [NSURL fileURLWithPath:file];
  CGImageDestinationRef out = CGImageDestinationCreateWithURL(
      (__bridge CFURLRef)url, CFSTR("public.jpeg"), 1, nil);
  CGImageDestinationAddImage(
      out, im, (__bridge CFDictionaryRef) @{
        (__bridge NSString *)kCGImageDestinationLossyCompressionQuality : @.977
      });
  if (!CGImageDestinationFinalize(out))
    exit(2);
  CFRelease(out);
  CGImageRelease(im);
  CGDataProviderRelease(prov);
  CGColorSpaceRelease(cs);
}
int main(int argc, char **argv) {
  @autoreleasepool {
    if (argc < 6) {
      fprintf(stderr, "render width start end step folder [samples]\n");
      return 2;
    }
    const int w = atoi(argv[1]), h = w * 9 / 16, first = atoi(argv[2]),
              end = atoi(argv[3]), step = atoi(argv[4]),
              samples = argc >= 7 ? atoi(argv[6]) : 4;
    NSString *dir = [NSString stringWithUTF8String:argv[5]];
    id<MTLDevice> device = MTLCreateSystemDefaultDevice();
    auto queue = [device newCommandQueue];
    NSError *err = nil;
    auto source = [NSString stringWithContentsOfFile:@"studio/watch.metal"
                                            encoding:NSUTF8StringEncoding
                                               error:&err];
    check(source, err);
    auto library = [device newLibraryWithSource:source options:nil error:&err];
    check(library, err);
    FILE *f = fopen("build/watch.bin", "rb");
    if (!f)
      return 3;
    unsigned clock[4];
    if (fread(clock, 4, 4, f) != 4 || memcmp(clock, "TMP3", 4) ||
        clock[1] != 60 || clock[2] != 45 * clock[1] || !clock[3] || first < 0 ||
        step < 1 || first >= end || end > clock[2]) {
      fprintf(stderr,
              "Rebuild the 60 fps scene cache and check the frame range.\n");
      return 4;
    }
    std::vector<unsigned> starts(clock[2] + 1);
    if (fread(starts.data(), 4, starts.size(), f) != starts.size() ||
        starts.front() != 0 || starts.back() != clock[3] ||
        !std::is_sorted(starts.begin(), starts.end()))
      return 4;
    unsigned n[4];
    fread(n, 4, 4, f);
    auto readBuf = [&](size_t size) {
      auto buf = [device newBufferWithLength:size
                                     options:MTLResourceStorageModeShared];
      if (fread(buf.contents, 1, size, f) != size)
        exit(4);
      return buf;
    };
    auto materials = readBuf(n[3] * 32), vertices = readBuf((n[0] + n[1]) * 32);
    int stride = 96 + n[2] * 64;
    auto keys = readBuf(stride * clock[3]);
    fclose(f);
    fprintf(stderr, "%d triangles, %d groups, %d materials\n",
            (n[0] + n[1]) / 3, n[2], n[3]);
    auto renderPipeline = [&](bool glass) {
      auto pd = [[MTLRenderPipelineDescriptor alloc] init];
      pd.vertexFunction = [library newFunctionWithName:@"vert"];
      pd.fragmentFunction =
          [library newFunctionWithName:glass ? @"crystal" : @"shade"];
      pd.rasterSampleCount = samples;
      auto att = pd.colorAttachments[0];
      att.pixelFormat = MTLPixelFormatRGBA16Float;
      if (glass) {
        att.blendingEnabled = YES;
        att.sourceRGBBlendFactor = MTLBlendFactorSourceAlpha;
        att.destinationRGBBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
        att.sourceAlphaBlendFactor = MTLBlendFactorZero;
        att.destinationAlphaBlendFactor = MTLBlendFactorOne;
      }
      pd.depthAttachmentPixelFormat = MTLPixelFormatDepth32Float;
      NSError *e = nil;
      auto p = [device newRenderPipelineStateWithDescriptor:pd error:&e];
      check(p, e);
      return p;
    };
    auto solid = renderPipeline(false), transparent = renderPipeline(true);
    auto compute = [&](NSString *name) {
      NSError *e = nil;
      auto p = [device
          newComputePipelineStateWithFunction:[library newFunctionWithName:name]
                                        error:&e];
      check(p, e);
      return p;
    };
    auto lighting = compute(@"ambient"), lens = compute(@"finish");
    auto dd = [[MTLDepthStencilDescriptor alloc] init];
    dd.depthCompareFunction = MTLCompareFunctionLess;
    dd.depthWriteEnabled = YES;
    auto depth = [device newDepthStencilStateWithDescriptor:dd];
    dd.depthCompareFunction = MTLCompareFunctionGreater;
    auto reverse = [device newDepthStencilStateWithDescriptor:dd];
    auto texture = [&](MTLPixelFormat fmt, int ms, bool cpu = false) {
      auto d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt
                                                                  width:w
                                                                 height:h
                                                              mipmapped:NO];
      d.sampleCount = ms;
      if (ms > 1)
        d.textureType = MTLTextureType2DMultisample;
      d.storageMode = cpu      ? MTLStorageModeShared
                      : ms > 1 ? MTLStorageModeMemoryless
                               : MTLStorageModePrivate;
      d.usage = ms > 1
                    ? MTLTextureUsageRenderTarget
                    : (MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead |
                       MTLTextureUsageShaderWrite);
      return [device newTextureWithDescriptor:d];
    };
    auto color = texture(MTLPixelFormatRGBA16Float, 1),
         blur = texture(MTLPixelFormatRGBA16Float, 1);
    auto accumulated = texture(MTLPixelFormatRGBA16Float, 1);
    auto dest = texture(MTLPixelFormatRGBA8Unorm, 1, true);
    auto rp = [MTLRenderPassDescriptor renderPassDescriptor];
    auto att = rp.colorAttachments[0];
    att.texture =
        samples > 1 ? texture(MTLPixelFormatRGBA16Float, samples) : color;
    att.loadAction = MTLLoadActionClear;
    att.clearColor = MTLClearColorMake(0, 0, 0, -1024);
    if (samples > 1) {
      att.resolveTexture = color;
      att.storeAction = MTLStoreActionMultisampleResolve;
    } else
      att.storeAction = MTLStoreActionStore;
    rp.depthAttachment.clearDepth = 0.;
    rp.depthAttachment.texture = texture(MTLPixelFormatDepth32Float, samples);
    rp.depthAttachment.loadAction = MTLLoadActionClear;
    rp.depthAttachment.storeAction = MTLStoreActionDontCare;
    auto shadowTex = [MTLTextureDescriptor
        texture2DDescriptorWithPixelFormat:MTLPixelFormatDepth32Float
                                     width:3072
                                    height:3072
                                 mipmapped:NO];
    shadowTex.storageMode = MTLStorageModePrivate;
    shadowTex.usage = MTLTextureUsageRenderTarget | MTLTextureUsageShaderRead;
    auto shadow = [device newTextureWithDescriptor:shadowTex];
    auto srp = [MTLRenderPassDescriptor renderPassDescriptor];
    srp.depthAttachment.texture = shadow;
    srp.depthAttachment.loadAction = MTLLoadActionClear;
    srp.depthAttachment.storeAction = MTLStoreActionStore;
    auto spd = [[MTLRenderPipelineDescriptor alloc] init];
    spd.vertexFunction = [library newFunctionWithName:@"lightPass"];
    spd.depthAttachmentPixelFormat = MTLPixelFormatDepth32Float;
    auto spl = [device newRenderPipelineStateWithDescriptor:spd error:&err];
    check(spl, err);
    for (int i = first; i < end; i += step) {
      @autoreleasepool {
        auto start = std::chrono::steady_clock::now();
        auto cb = [queue commandBuffer];
        const unsigned exposures = starts[i + 1] - starts[i];
        for (unsigned sample = 0; sample < exposures; sample++) {
          const NSUInteger offset = (starts[i] + sample) * stride;
          auto pre = [cb renderCommandEncoderWithDescriptor:srp];
          [pre setRenderPipelineState:spl];
          [pre setDepthStencilState:depth];
          [pre setVertexBuffer:vertices offset:0 atIndex:0];
          [pre setVertexBuffer:keys offset:offset atIndex:1];
          [pre setDepthBias:.5 slopeScale:1.55 clamp:.001];
          [pre drawPrimitives:MTLPrimitiveTypeTriangle
                  vertexStart:0
                  vertexCount:n[0]];
          [pre endEncoding];
          auto encoder = [cb renderCommandEncoderWithDescriptor:rp];
          [encoder setFragmentTexture:shadow atIndex:0];
          [encoder setVertexBuffer:vertices offset:0 atIndex:0];
          [encoder setVertexBuffer:keys offset:offset atIndex:1];
          [encoder setFragmentBuffer:materials offset:0 atIndex:0];
          [encoder setFragmentBuffer:keys offset:offset atIndex:1];
          [encoder setDepthStencilState:reverse];
          [encoder setRenderPipelineState:solid];
          [encoder drawPrimitives:MTLPrimitiveTypeTriangle
                      vertexStart:0
                      vertexCount:n[0]];
          [encoder setRenderPipelineState:transparent];
          [encoder setCullMode:MTLCullModeBack];
          [encoder setFrontFacingWinding:MTLWindingCounterClockwise];
          [encoder drawPrimitives:MTLPrimitiveTypeTriangle
                      vertexStart:n[0]
                      vertexCount:n[1]];
          [encoder endEncoding];
          for (int p = 0; p < 2; p++) {
            auto ce = [cb computeCommandEncoder];
            [ce setComputePipelineState:p ? lens : lighting];
            [ce setBuffer:keys offset:offset atIndex:0];
            [ce setTexture:p ? blur : color atIndex:0];
            [ce setTexture:p ? dest : blur atIndex:1];
            if (p) {
              unsigned exposure[] = {sample, exposures};
              [ce setTexture:accumulated atIndex:2];
              [ce setBytes:exposure length:sizeof(exposure) atIndex:1];
            }
            [ce dispatchThreads:MTLSizeMake(w, h, 1)
                threadsPerThreadgroup:MTLSizeMake(16, 16, 1)];
            [ce endEncoding];
          }
        }
        [cb commit];
        [cb waitUntilCompleted];
        check(cb.error ? nil : cb, cb.error);
        save(dest, i, dir);
        double elapsed = std::chrono::duration<double>(
                             std::chrono::steady_clock::now() - start)
                             .count();
        fprintf(stderr, "%04d %.3f s\n", i, elapsed);
      }
    }
    return 0;
  }
}
