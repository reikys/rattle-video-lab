# 패딩된 4K LEFT I420에서 1080p NV12만 만들기

`--half-only`를 지정하면 1920×1080 NV12만 생성합니다. 960×540 파일은 만들지 않으며 기본 두 해상도 동작은 그대로입니다. 픽셀 연산은 정식 컴파일러의 Rattle O3 경로로 실행하지만 형식 증명을 완료한 것은 아닙니다.

입력은 LEFT 크로마 위치가 확인된 3840×2160 8비트 I420, 1–240프레임, Y/U/V 행 간격 4096/2048/2048바이트입니다. 원시 파일에 크로마 위치나 시간 정보는 들어 있지 않습니다. 이 모드는 CENTER, 무패딩 입력, 감마, 압축 영상, 오디오를 지원하지 않습니다. 배포 바이너리 지원 환경은 Linux x86-64-v3(AVX2)입니다. 이 바이너리의 macOS/Windows 동작은 검증하지 않았습니다.

```sh
./bin/rattle-pyramid-nv12 --input sample/one-4k-left-padded.i420 \
  --output-dir out-left-1080 --padded-i420 --chroma-left --half-only --json
(cd out-left-1080 && sha256sum --strict -c ../sample/left-1080-expected.sha256)
```

결과는 3,110,400바이트 `half-1920x1080.nv12` 한 파일입니다. JSON의 `quarter`는 `null`이고 기존 경로를 덮어쓰지 않습니다. 성능 비교는 원시 파일을 읽어 결과 파일을 안전하게 저장하기까지이며, 코덱 처리나 캐시 없는 입력에 그대로 적용할 수 없습니다. 자세한 실행 조건은 [영문 안내](RAW-PADDED-LEFT-1080.md)를 참고하세요.
