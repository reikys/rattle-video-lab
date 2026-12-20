# Exact corresponding source for the bundled FFmpeg libraries

Upstream FFmpeg revision 74e4393595cf2b5857f0da925c4e0dd74ea306e5.
The bundled archive is the unmodified upstream source used to build these
shared libraries. No patch is applied for the distributed binaries. Code
is licensed LGPL 2.1 or later for this configuration (see COPYING.LGPLv2.1).
Upstream license and attribution information are at https://ffmpeg.org/legal.html.
The separate proof-only library change used for a local replacement test is
not distributed as a project runtime binary.

Known toolchain for byte-identical local rebuilding: x86-64 Linux, Debian GCC
14.2.0-19, GNU Make, GNU binutils, NASM 2.16.03. Main source-build recipe:

    mkdir source obj
    tar -xzf ffmpeg-74e4393595cf2b5857f0da925c4e0dd74ea306e5.tar.gz       --strip-components=1 -C source
    cd obj
    ../source/configure --x86asmexe=nasm --enable-shared --disable-static       --disable-autodetect --disable-doc --disable-network --disable-everything       --disable-ffplay --disable-ffprobe --enable-ffmpeg --enable-swscale       --enable-decoder=h264,rawvideo,wrapped_avframe       --enable-encoder=rawvideo,wrapped_avframe --enable-demuxer=mov,rawvideo,h264       --enable-parser=h264 --enable-muxer=null,rawvideo,framemd5       --enable-filter=scale,format,null,split --enable-protocol=file,pipe
    make -j4 libavformat/libavformat.so libavcodec/libavcodec.so       libswresample/libswresample.so libavutil/libavutil.so

The byte-identity check used source and object directories named source and obj
under /out in an isolated Linux environment. Other toolchains or build paths
can change binary hashes. Use readelf -d to get each SONAME. In your writable
copy of the extracted archive, replace the matching file under lib/ with
an ABI-compatible build using that SONAME. The unchanged launcher and core
load the shared libraries from the extracted archive. The supplied bin/
executables are not statically linked to these FFmpeg libraries.

The independent Rattle source and separate bridge/launcher code are not
part of FFmpeg. The local FFmpeg pin does not constitute legal or patent advice.
