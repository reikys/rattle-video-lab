# 패딩이 있는 4K I420 입력
3840×2160 8비트 CENTER I420을 1080p·540p NV12 두 파일로 변환합니다.
Y/U/V 행 간격은 각각 4096/2048/2048바이트입니다. 헤더 없이 완전한
프레임 1~240개를 담은 파일만 받습니다. 패딩은 읽지만 픽셀로 쓰지 않습니다.
기본값은 휘도 값을 다시 매핑하지 않습니다. --luma-gamma-08을 붙이면
감마 0.8을 적용합니다. 두 경우 모두 색공간 변환은 아닙니다. 기존 패딩 없는 입력 모드는 그대로입니다.

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-center-padded.i420 \
  --output-dir padded-preview --chroma-center --padded-i420 --json
(cd padded-preview && sha256sum --strict -c ../sample/expected.sha256)
```

기존 출력 경로는 덮어쓰지 않습니다. Linux x86-64-v3(AVX2) 전용이며,
신뢰할 수 있는 로컬 파일시스템과 변경되지 않는 입력/설치가 필요합니다.
압축 영상·오디오·타임스탬프·macOS·Windows는 지원 범위가 아닙니다.
[세부 조건과 오류 처리](RAW-PADDED-PLAIN.md)

작업 중 원본을 수정하거나 잘라내지 마세요. 패딩 모드는 원본 파일을 읽기 전용으로 매핑합니다.
시스템 glibc 2.34 이상이 필요합니다.
