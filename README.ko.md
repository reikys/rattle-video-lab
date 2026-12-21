# Rattle Video Lab

## 1080p만 출력하는 패딩 LEFT 경로: 캐시된 입력에서 FFmpeg 9.1 대비 1.61배

새 `--half-only` 옵션은 LEFT 4K I420에서 1080p NV12만 만들고 540p 파일은 생성하지 않습니다. 기존 두 해상도 옵션은 그대로입니다.

AMD EPYC 7763 논리 CPU 네 개, 같은 입력과 출력으로 파일 읽기부터 안전한 저장까지 측정했습니다. 캐시된 입력으로 24쌍을 측정한 중앙값은 Rattle **83.4ms**, 최적화한 FFmpeg **135.6ms**였으며 모든 출력 바이트가 일치했습니다. 캐시 없는 저장장치나 H.264 전체 처리에 이 배속을 적용할 수 없습니다.

![같은 1080p를 만드는 원시 영상 처리의 캐시 조건별 중앙값](assets/alpha21-padded-left-1080.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.21) · [한국어 사용법](RAW-PADDED-LEFT-1080.ko.md) · [벤치마크와 원자료](BENCHMARK-PADDED-LEFT-1080.md)

## LEFT 색차를 유지하는 4K 두 해상도 변환: FFmpeg 9.1 대비 1.54~2.06배

alpha.20은 LEFT로 확인한 패딩 4K I420을 CENTER로 바꾸거나 감마를
적용하지 않고 1080p·540p NV12로 변환합니다. 같은 논리 CPU 네 개로
최적화한 FFmpeg 9.1을 비교했으며, 측정 구간의 출력 51,840프레임이
모두 바이트 단위로 일치했습니다. 별도 검증용 Lucy 탐사선 준비 영상에서는
1.55배였습니다(짝비교 95% 구간 1.49~1.80).
Linux AVX2 원시 영상 전처리 결과이며 H.264 변환 속도는 아닙니다.

![LEFT 원시 영상의 파일 입출력을 포함한 처리 속도와 95% 구간](assets/alpha20-padded-left-vs-ffmpeg.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.20) · [한국어 사용법](RAW-PADDED-LEFT.ko.md) · [벤치마크와 원자료](BENCHMARK-PADDED-ALPHA20.md)

## 패딩 4K를 감마 없이 두 NV12로: 1.39~1.51배

alpha.19는 패딩이 있는 4K CENTER I420을 별도 감마 조정 없이
1080p·540p NV12로 변환합니다. 같은 4개 구간으로 나눈 FFmpeg 9.1
libswscale 대비 위 속도를 확인했고, 출력 59,520프레임의 바이트가
모두 일치했습니다. 감마 모드는 그대로 사용할 수 있습니다.
Linux AVX2 원시 영상 전처리 결과이며 H.264 트랜스코딩 수치가 아닙니다.

![감마 없는 패딩 원시 영상의 동등 비교 및 신뢰구간.](assets/alpha19-padded-plain-vs-ffmpeg.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.19) · [한국어 사용법](RAW-PADDED-PLAIN.ko.md) · [벤치마크와 원자료](BENCHMARK-PADDED-ALPHA19.md)

## 패딩이 있는 4K I420 → 1080p·540p NV12: 1.34~1.42배

동일하게 네 작업으로 나눈 FFmpeg 9.1 libswscale 기준 대비, 파일을
읽어 두 결과물을 저장하는 작업에서 중앙 배속 1.34~1.42배를 기록했습니다.
별도 영상까지 포함한 80,640프레임의 출력 바이트가 모두 일치했습니다.
Linux x86-64 AVX2의 4096/2048/2048 행 간격 원시 입력과 고정 감마
0.8에 대한 결과이며 H.264 변환 속도가 아닙니다.

![최적 기준 대비 네 작업 병렬 처리 속도 및 95% 구간.](assets/alpha18-padded-vs-ffmpeg.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.18) · [빠른 시작](RAW-PADDED.ko.md) · [측정 조건 및 원자료](BENCHMARK-PADDED-ALPHA18.md)

## 4K 원시 영상 감마·두 해상도 동시 출력: FFmpeg 9.1 대비 1.44~1.46배

4K CENTER I420 파일 하나에서 **1080p와 540p NV12**를 만들고, 각 해상도의
밝기 값에 고정 감마 0.8을 적용합니다. 별도 검증용 Rhine aerial을 포함한
실사 기반 입력 세 종에서 **5,760개 출력 프레임이 바이트 단위로 일치**했습니다.
Linux x86-64 AVX2 전용입니다. 감마 옵션을 켠 경우의 비교이며, 기본 모드나
H.264 변환 속도를 뜻하지 않습니다.

![alpha.17과 최적화 FFmpeg 9.1의 짝비교 1.44~1.46배. 95% 신뢰구간 포함.](assets/alpha17-gamma-vs-ffmpeg.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.17) · [실행법](RAW-DUAL-NV12-GAMMA.md) · [측정과 원자료](BENCHMARK-RAW-GAMMA-ALPHA17.md) · [English](README.md)

## 4K 원시 영상에서 NV12 두 해상도 동시 출력: 2160p Demo에서 1.28~1.32배

4K CENTER I420 파일 하나를 읽어 **1080p·540p NV12**를 함께 생성합니다.
2160p Demo 실사 입력에서 최적화한 FFmpeg 9.1 대비 **1.28~1.32배**를
두 번의 측정에서 확인했습니다. 두 입력 모두 바이트 단위로 일치했지만,
Cloud 영상은 두 번째 측정에서 속도 우위가 확인되지 않았고 p95는 두 번
모두 느렸습니다. Linux x86-64 AVX2 전용이며 H.264 변환과는 별개입니다.

![FFmpeg 대비 첫 측정과 재측정. 2160p Demo의 속도 우위는 재현됐지만 Cloud는 그렇지 않았습니다.](assets/alpha16-raw-nv12-vs-ffmpeg.svg)

[Linux 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.16) · [실행법](RAW-DUAL-NV12.md) · [측정과 원자료](BENCHMARK-RAW-DUAL-NV12-ALPHA16.md) · [English](README.md)

H.264에서 지정 시점의 미리보기를 만들려면 아래 alpha.15를 사용하세요.

## alpha.15 공개본의 동시 4K 미리보기

**요청을 묶어 디코딩한 FFmpeg 9.1 대비 1.23배** (짝비교 95% 구간 **1.20–1.26배**). 두 실사 4K 영상에서 1080p 미리보기를 동시에 뽑았고, 같은 캐시와 논리 CPU 네 개를 사용했습니다. 공개본과 FFmpeg의 전체 시간 중앙값은 **6.62초 대 8.22초**였으며 픽셀과 원본 타임스탬프는 모두 일치했습니다.

![공개 alpha.15 6.62초, 묶음 FFmpeg 8.22초. 짝비교 1.23배.](assets/alpha15-public-vs-grouped.svg)

[Linux alpha.15 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [실행법](SESSION-PREVIEW.md) · [측정과 원자료](BENCHMARK-PUBLIC-GROUPED-ALPHA15.md) · [English](README.md)

시점별로 FFmpeg를 따로 실행한 비교는 **1.97배**였습니다. 이보다 빠른 묶음 디코딩 기준을 대표 수치로 사용합니다. 전체 영상 변환 수치는 아닙니다.

## 별도 alpha.15 검증 빌드 결과

**동일한 재사용을 적용한 최적화 FFmpeg 9.1 대비 1.38배** (짝비교 95% 구간 **1.30–1.47배**). 두 영상의 동시 처리에서 논리 CPU 네 개를 공유했을 때, 전체 소요시간 중앙값은 **16.55초 → 11.69초**, 짝비교 CPU 시간은 51% 감소했습니다. 정확한 1080p 픽셀·원본 PTS 결과입니다. 범용 인코딩 비교가 아닙니다.

![같은 재사용을 적용한 도구의 alpha.15 동시 처리 짝비교](assets/alpha15-session-vs-ffmpeg.svg)

[Linux alpha.15 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [실행법](SESSION-PREVIEW.md) · [현재 벤치마크와 제한](BENCHMARK-SESSION-ALPHA15.md) · [English](README.md)

## alpha.15: 키프레임 직전 요청의 불필요한 디코딩 제거

지정된 키프레임을 출력하는데도 이전 구간을 다시 읽던 동작을 고쳤습니다. 두 실사 영상에서 같은 요청을 비교한 결과, alpha.14 대비 **11.92배**, **4.52배** 빨랐고 픽셀과 원본 타임스탬프는 일치했습니다. 엄격한 배치·세션의 키프레임 선택에 한정됩니다. 키프레임을 선택하지 않는 요청의 계획 값과 기존 단발 미리보기 경로는 바뀌지 않았습니다. 이 수치는 FFmpeg 대비가 아닙니다.

[Linux alpha.15 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.15) · [비교 방법과 적용 범위](BENCHMARK-IDR-ALPHA15.md) · [English](README.md)

![키프레임 직전 요청: alpha.15와 alpha.14 비교](assets/idr-boundary-alpha15.svg)

## 별도 alpha.14 동시 미리보기 결과

**동일한 캐시 조건의 최적화 FFmpeg 9.1 대비 1.37배** (짝비교 95% 구간 **1.23–1.45배**). 4K H.264 영상 두 개의 미리보기 요청을 논리 CPU 네 개에 함께 실행했을 때, 중앙값은 **15.18초 → 11.13초**, 짝비교 CPU 시간은 49% 감소했습니다. 처음 사용한 실사 영상을 포함해 픽셀과 원본 타임스탬프가 일치했습니다.

![동시 미리보기: alpha.14와 최적화 FFmpeg의 짝비교](assets/alpha14-session-vs-ffmpeg.svg)

[Linux alpha.14 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.14) · [세션 실행법](SESSION-PREVIEW.md) · [검증과 원자료](BENCHMARK-SESSION-ALPHA14.md) · [English](README.md)

세션 하나당 변경되지 않는 인증된 4K CFR24 H.264 입력 하나를 사용합니다. 각 작업은 별도 1080p I420 파일과 타임스탬프 JSON을 기록합니다. Linux x86-64 AVX2 전용이며, 범용 인코딩 비교는 아닙니다.

## 같은 4K 영상에서 미리보기 요청 일괄 처리

London과 Rhine Falls 실사 영상에서 겹치는 1080p 미리보기 요청 두 건을 처리할 때, alpha.13은 같은 일괄 최적화를 적용한 FFmpeg 9.1 대비 각각 **1.63배**, **1.78배**였습니다(짝비교 95% 구간 각각 1.52–1.73배, 1.69–1.89배). 픽셀과 PTS는 모든 실행에서 일치했습니다. Linux x86-64 AVX2와 지정된 CFR24 H.264 입력을 지원하며, 범용 인코딩 비교가 아닙니다.

![alpha.13 일괄 미리보기의 FFmpeg 대비 짝비교 배속](assets/alpha13-batch-vs-ffmpeg.svg)

[Linux alpha.13](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.13) · [실행 예시·원자료·제약](BENCHMARK-BATCH-ALPHA13.md) · [English](README.md)

## 별도 alpha.12 단일 미리보기 결과

**4K H.264 영상의 32개 시점을 1080p와 540p로 뽑는 전체 작업에서 최적화 FFmpeg 9.1 대비 1.76~1.85배.** alpha.12 배포용 바이너리로 동일한 논리 CPU 4개에서 두 NASA 영상의 픽셀과 PTS가 모두 일치했습니다. 두 영상의 중앙 실행시간은 각각 **9.36초 대 15.93초**, **14.24초 대 24.50초**였습니다. 배속은 실행별 짝비교 중앙값입니다.

![실사 두 건에서 4K 미리보기 전체 실행시간과 FFmpeg 대비 짝비교 배속](assets/cfr24-vs-ffmpeg.svg)

[Linux x86-64 AVX2 다운로드](https://github.com/reikys/rattle-video-lab/releases/tag/v0.1.0-alpha.12) · [벤치마크 원자료와 재현](BENCHMARK-POOL-ALPHA12.md) · [English](README.md)

`--parallel 4 --decode-mode cfr24`는 지원 조건에 맞는 24 fps 영상의 선택적 가속입니다. JSON의 `decode_route`로 실제 사용 경로를 확인할 수 있습니다. 영상 전체 변환·인코딩 비교는 아니며, macOS와 Windows는 검증되지 않았습니다.

**1080p만 출력한 별도 비교:** 같은 60초 SDO 영상에서 32개 시점을 뽑을 때 최적화 FFmpeg 9.1 대비 **1.94배**(짝비교 95% 구간 1.56~2.17배). 중앙 실행시간 15.87초 대 30.84초, 픽셀과 PTS 일치. [측정 조건·원자료·재현](BENCHMARK-POOL-ALPHA12-SINGLE1080.md)

![1080p 단일 출력 실행시간 비교](assets/alpha12-single1080.svg)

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






