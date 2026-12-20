# Rattle Video Lab v0.1.0-alpha.2

Rattle 엔진이 8비트 I420 원시 프레임의 색차 바이트를 NV12로 재배열합니다.
픽셀 값은 변경하지 않으며 실행에 Git, Rattle 컴파일러, FFmpeg가 필요하지 않습니다.

Linux x86-64, glibc 2.34 이상, 마운트된 `/proc`, `O_TMPFILE` 생성과 링크를
지원하는 파일시스템이 필요합니다. Mac 및 Windows 네이티브 실행은 검증하지 않았습니다.

```sh
sha256sum -c SHA256SUMS
./bin/run-bundled-example
sha256sum -c expected-output.sha256
```

예제는 3프레임 144바이트를 기록합니다. 기존 이름은 덮어쓰지 않습니다.
종료 코드 7이면 JSON 기록에 실패한 것이므로 재시도 전에 결과 파일을 확인하세요.
이 버전은 Stage0 `--unproved` 빌드이며 Rattle 속도 우위를 입증하지 않습니다.
[영문 사용법](README.md) · [라이선스](LICENSE)
