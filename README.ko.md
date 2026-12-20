# Rattle Video Lab

**4K 영상의 32개 시점을 1080p·540p로 동시에 출력할 때, 최적화 FFmpeg 9.1 대비 1.33배.**
NASA ISS 영상으로 같은 논리 CPU 4개에서 **3.84초 대 5.12초**를 기록했습니다. 픽셀과 PTS는 일치했고 짝비교 95% 구간은 **1.23~1.55배**였습니다(12쌍). [비교 조건과 재현법](BENCHMARK-POOL-ALPHA11.md)

![32시점 듀얼 출력에서 alpha.11 3.84초 대 FFmpeg 9.1 5.12초](assets/pool-alpha11-dense.svg)

`--parallel 4 --chroma left`로 측정한 Linux 경로입니다. 전체 영상 트랜스코딩이나 인코딩 비교가 아닙니다. 이전 [7시점 듀얼](BENCHMARK-POOL-ALPHA10.md)과 [1080p 단일 출력](BENCHMARK-POOL-ALPHA10-SINGLE.md)은 alpha.10 별도 실험입니다. [지원 범위와 사용법](SPARSE-PREVIEW.md)

**별도 CENTER 실영상 비교:** NASA 태양 관측 영상의 32시점 듀얼 출력에서 **FFmpeg 9.1 대비 1.37배**(4.61초 대 6.24초), 픽셀과 PTS 일치. [원자료·재현](BENCHMARK-POOL-ALPHA11-CENTER.md)

**60초 영상 비교:** 영상 전체의 32시점은 **1.40배**, 후반 7시점은 **1.24배**였습니다. 최적화 FFmpeg 9.1과 두 크기의 출력·PTS를 동일하게 맞췄습니다. [원자료·재현](BENCHMARK-POOL-ALPHA11-60S.md)

**4K 원시 I420에서 1080p와 540p를 한 번에 출력합니다. 단일 논리 CPU에서 FFmpeg 9.1 대비 2.42–3.29배였습니다.**

**별도 NV12 변환 비교:** alpha.5는 같은 작업에서 **FFmpeg 9.1 대비 3.42배**, **첫 공개판 대비 31.4배** 빨랐습니다. [원자료](BENCHMARK-RELEASE-NV12.md).

Rattle Video Lab은 자동화 작업용 Linux CLI입니다. 원시 I420 프레임을
NV12로 바꾸고, 밝기 LUT를 적용하고, 4K I420을 1080p로 줄입니다. 외부
FFmpeg를 호출하지 않고 Rattle 엔진으로 직접 처리하며, 처리 프레임 수와
오류를 JSON으로 읽을 수 있습니다.

[공개 Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases) · [실행 예제](README.md#quick-start) · [English](README.md)

## alpha.6: 1080p·540p 동시 출력

![4K CENTER I420에서 1080p와 540p를 함께 만드는 FFmpeg 비교](assets/raw-center-pyramid.svg)

원시 CENTER I420 입력 두 건에서 결과가 FFmpeg와 바이트 단위로 같았습니다.
논리 CPU 4개 예산에서는 **1.36–1.46배**였고, 한 시험의 p95는 FFmpeg가 더 짧았습니다.
[새 기능의 실행 예제·측정법·원자료](BENCHMARK-RAW-PYRAMID.md)

## 이전 alpha.5의 NV12 및 LEFT 실측

![같은 raw NV12 변환에서 FFmpeg 9.1은 38.8ms, Rattle alpha.5는 9.3ms. 짝비교 3.42배, 95% 구간 2.36–6.21배.](assets/ffmpeg-nv12-comparison.svg)

| 원시 프레임 작업 | FFmpeg 9.1 대비 | 짝비교 95% 구간 |
|:--|--:|--:|
| 960×540 I420→NV12, 논리 CPU 1개 | **3.42배** | 2.36–6.21배 |
| 4K LEFT I420→1080p, 논리 CPU 1개 | **2.17배** | 1.62–2.69배 |
| 4K LEFT I420→1080p, 논리 CPU 4개 예산 | **1.34배** | 1.10–1.57배 |

NV12는 같은 입력 24프레임을 파일 읽기부터 출력 닫기까지 12쌍 비교했습니다.
중앙 실행 시간은 Rattle 9.3 ms, FFmpeg 38.8 ms였고, 배속은 회차별 비율의
중앙값입니다. 별도 4K LEFT 시험은 CPU 조건마다 24쌍 비교했습니다.
두 작업 모두 출력 바이트가 일치했습니다.

[NV12 측정법·원자료·버전 기록](BENCHMARK-RELEASE-NV12.md) · [4K LEFT 측정 자료](BENCHMARK-RAW-LEFT.md)

## 원시 프레임 도구의 지원 범위

- **I420→NV12:** packed 8비트 원시 프레임 변환. 선택적으로 밝기 LUT 적용.
- **4K→1080p:** [CENTER](BENCHMARK-RAW-CENTER.md) 또는 [BT.709 제한 범위 LEFT](BENCHMARK-RAW-LEFT.md).
  raw 파일의 색차 위치는 호출자가 지정합니다.
- **1080p·540p 동시에:** `rattle-pyramid --chroma-center`로 한 번 읽어 두 해상도 출력.
- **한 번 읽어 두 결과 만들기:** 원본 크기 NV12와 절반 크기 CENTER I420.

Linux x86-64-v3(AVX2), glibc 2.34+, 마운트된 `/proc`이 필요합니다.
공식 Rattle O3 빌드이며 애플리케이션 증명은 수행하지 않았습니다. 압축
영상 디코딩·인코딩, 컨테이너·오디오 처리, 네이티브 macOS·Windows는
지원하지 않습니다. 위 배속은 FFmpeg 전체 파이프라인 비교가 아닙니다.
별도의 [H.264 미리보기](SPARSE-PREVIEW.md)는 Linux AVX2와 glibc 2.35 이상이 필요합니다.



