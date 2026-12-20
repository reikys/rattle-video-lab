# Rattle Video Lab

**alpha.5: 같은 raw I420→NV12 작업에서 alpha.1 대비 31.4배.**

Linux **x86-64-v3(AVX2)** 공개 알파입니다. Rattle CLI는 I420→NV12 변환,
밝기 LUT, 4K CENTER·LEFT I420→1080p 축소, 한 번 읽어 원본 크기 NV12와
절반 크기 CENTER I420을 함께 출력하는 모드를 지원합니다. 실행 시 FFmpeg를
호출하지 않습니다. 공식 Rattle O3 빌드이며 애플리케이션 증명은 수행하지 않았습니다.

[alpha.5 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.5) · [실행 예제](README.md#quick-start) · [영문 README](README.md)

## 릴리즈 간 속도 개선

동일한 960×540 원시 프레임 24장을 비교했을 때 alpha.5는
**alpha.1 대비 31.4배, FFmpeg 9.1 대비 3.42배** 빨랐습니다. 중앙
실행 시간은 각각 295.8 ms, 38.8 ms, 9.3 ms였습니다(alpha.1, FFmpeg, alpha.5
순서). 같은 논리 CPU에서 12회씩 교차 실행했으며 출력은 바이트 단위로 같았습니다.

![공개 릴리즈 5개의 동일한 NV12 작업 속도와 95% 구간](assets/release-nv12-comparison.svg)

속도 개선의 대부분은 alpha.3의 O3 적용에서 나왔습니다. alpha.4와 alpha.5는
지원 기능을 넓혔고, 같은 NV12 작업에서 추가 속도 개선은 뚜렷하지 않았습니다.
[측정 방법·원자료·재실행 방법](BENCHMARK-RELEASE-NV12.md)

## alpha.5의 4K LEFT 축소

공개 alpha.5 패키지에서 4K LEFT I420→1080p I420은 고정 FFmpeg 9.1 대비
**논리 CPU 1개에서 2.17배**(95% 구간 1.62–2.69), **4개 예산에서 1.34배**
(1.10–1.57)였습니다. 독립 영상 기반 입력으로 조건별 24쌍 모두 바이트가 일치했습니다.

![공개 alpha.5의 4K LEFT 축소 결과: 논리 CPU 1개 2.17배, 4개 예산 1.34배](assets/raw-left-packaged.svg)

`--box2-left`는 제한 범위 BT.709, LEFT 색차 위치의 3840×2160 packed
8비트 I420에서만 사용합니다. 원시 파일의 색차 위치는 호출자가
지정합니다. [실행 명령·픽셀 비교·원자료](BENCHMARK-RAW-LEFT.md)

## 이전 버전의 측정 기록

- [alpha.4의 원시 CENTER 4K→1080p 검증](BENCHMARK-RAW-CENTER.md)
- [alpha.3의 감마 없는 NV12 변환](BENCHMARK-PLAIN-NV12.md)
- [이전 감마 LUT + NV12 실험](BENCHMARKS.md)
- [릴리즈 노트](RELEASE-NOTES.md)

## 지원 범위

현재 Linux x86-64-v3용 원시 프레임 도구입니다. 압축 디코딩·인코딩,
컨테이너·오디오·타임스탬프 처리, 네이티브 macOS·Windows는 지원하지 않습니다.
NV12 변환, 4K 원시 축소, H.264 전체 파이프라인의 성능은 서로 별개입니다.
