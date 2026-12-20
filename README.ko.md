# Rattle Video Lab

Linux **x86-64-v3(AVX2 포함)** 프리릴리즈입니다. AI 에이전트가 8비트 packed
I420을 NV12로 변환하고, full-range 밝기 LUT를 적용하거나, 4K 입력을 한
번 읽어 원본 크기 NV12와 절반 크기 CENTER I420으로 저장할 수 있습니다.
동봉 예제에는 Git, Rattle 컴파일러, FFmpeg 설치가 필요 없습니다.

![원시 감마 0.8 및 NV12 출력 비교: Sintel 2.28배, Flower 2.10배. 각 24쌍, 단일 CPU, 출력 바이트 일치.](assets/raw-gamma-nv12.svg)

고정 FFmpeg 9.1과 같은 단일 논리 CPU에서 비교했습니다. 원시 파일
읽기부터 닫기까지 측정한 짝비교 중앙값은 **Sintel 2.28배**(95% 구간
2.09–2.65), **Flower 2.10배**(1.73–2.22)였습니다. 두 영상은 입력당
120프레임, 24쌍이며 양쪽 출력이 바이트 단위로 일치했습니다.

공식 소스에서 O3로 빌드했으며 애플리케이션 증명은 수행하지 않았습니다.
수치는 감마 0.8 밝기 코드값 처리와 NV12 변환의 결합 작업에만 해당합니다.
압축 디코딩·인코딩·컨테이너·오디오 처리나 macOS·Windows는 이 번들이
지원하지 않습니다. 별도 H.264 전체 파이프라인 목표는 아직 미달입니다.

[영문 소개와 바로 실행할 명령](README.md#quick-start) ·
[측정 조건·원자료](BENCHMARKS.md)

### 밝기 LUT 없는 순수 I420 → NV12 변환

![기존 Linux alpha.3에서 Flower 2.49배, Sintel 2.34배. 단일 CPU, 영상당 24쌍, FFmpeg와 출력 바이트 일치.](assets/plain-i420-nv12.svg)

이미 공개된 **v0.1.0-alpha.3**의 Linux 바이너리를 다시 받아 검증했습니다.
최적화한 고정 FFmpeg 9.1과 같은 단일 논리 CPU에서 120프레임을 변환했을 때,
짝비교 중앙값은 **Flower 2.49배**(95% 구간 2.24–2.76),
**Sintel 2.34배**(2.15–2.48)였습니다. 각 24쌍에서 NV12 출력이 바이트
단위로 일치했습니다. 감마 LUT·범위 변환·리사이즈·압축 디코딩·인코딩은
측정에 포함하지 않았습니다. 위 감마 0.8 결과와는 별개이며 새 릴리즈가 아닙니다.

[원자료](evidence/plain-nv12-runs.csv) · [요약과 해시](evidence/plain-nv12-summary.json)
· [재현 절차](BENCHMARK-PLAIN-NV12.md)
