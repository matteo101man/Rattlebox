# rb_codec parity

| Bevy feature | done / partial / missing | where | note |
|---|---|---|---|
| PNG loading (`image`) | done | src/png.rt | all colour types and depths, Adam7 |
| PNG saving (screenshots) | done | src/png.rt | 8-bit RGB/RGBA, 16-bit RGBA |
| JPEG | done | src/jpeg.rt | baseline and progressive Huffman; arithmetic, CMYK, 12 bit refused; no EXIF turn |
| Radiance HDR | done | src/hdr.rt | RGB floats |
| KTX2, Basis, DDS, EXR | missing | | |
| zlib / deflate | done | src/zlib.rt | verified codec of rattle/examples/zlib |
| JSON | done | src/json.rt | tree only; no serialisation |
| WAV | done | src/wav.rt | PCM 8/16/24/32, float32; `layout` and `convert` for streaming |
| Ogg Vorbis | partial | src/vorbis/ | floor 1 only; whole file, no streaming |
| FLAC, MP3 | missing | | |
