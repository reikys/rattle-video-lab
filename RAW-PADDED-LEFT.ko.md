# 패딩 4K 영상의 LEFT 색차 위치를 유지하는 NV12 변환

LEFT로 확인한 8비트 3840×2160 I420 입력을 한 번에 1080p와 540p NV12로 변환합니다.
CENTER로 바꾸거나 감마를 적용하지 않습니다. 고정된 x86-64용 FFmpeg 9.1 AREA의 첫 열과
마지막 행 반올림 규칙을 두 축소 단계에서 각각 검증합니다.

Linux x86-64-v3(AVX2), glibc 2.34+, 신뢰할 수 있는 로컬 경로가 필요합니다.
Y/U/V 행 간격은 4096/2048/2048바이트, 입력은 완전한 1–240프레임으로 제한됩니다.
raw 파일에는 색차 위치 메타데이터가 없습니다. 입력 위치를 실제로 확인하고 명시해야 하며,
자동 감지나 색 행렬·범위 변환은 하지 않습니다. LEFT와 감마 조합, 패딩 없는 LEFT,
압축 입력, macOS·Windows는 이 기능의 지원 범위가 아닙니다.

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-left-padded.i420 \
  --output-dir output-left --padded-i420 --chroma-left --json
(cd output-left && sha256sum -c ../sample/left-expected.sha256)
```

기존 출력 폴더를 덮어쓰지 않으며, 성공한 경우 두 파일을 함께 공개합니다.
[영문 안내](RAW-PADDED-LEFT.md)
