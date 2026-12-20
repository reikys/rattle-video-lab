# Rattle Video Lab

이 알파는 압축되지 않은 8비트 I420 프레임을 NV12로 바꿉니다. 픽셀 값은
그대로이며 색차 바이트 배치만 바뀝니다. 영상 변환은 Rattle 엔진에서 실행되고,
런처는 파일과 실행 결과를 관리합니다. 내부에서 FFmpeg를 호출하지 않습니다.

[영문 빠른 시작](README.md#quick-start)에서 동봉된 샘플 실행과 체크섬 확인
방법을 볼 수 있습니다. Linux x86-64 대상이며 너비와 높이는 짝수여야 하고
1920×1080까지 지원합니다. 설치에 필요한 glibc 버전과 `/proc` 조건은 영문판에 나와 있습니다. 컨테이너 디코딩, 인코딩, 프레임 타이밍 정보,
stride 패딩, Mac·Windows는 이 버전의 지원 범위가 아닙니다.

읽기·쓰기가 신뢰되는 작업 폴더와 검증된 설치 경로에서만 사용하세요.
이 버전은 공식 Stage0의 `--unproved` 빌드입니다. O3, 형식적 검증,
종단간 속도 우위는 주장하지 않습니다.

## 성능 비교

![FFmpeg와 Rattle Stage0 알파의 전체 변환 시간](assets/alpha-nv12-wall-time.svg)

Linux 1080p 48프레임의 I420→NV12 전체 변환을 같은 CPU 코어에서 12쌍 측정했습니다.
중앙값은 FFmpeg 0.338초, Rattle Stage0 알파 3.225초이며, 출력은 모두 바이트 단위로 일치했습니다.
별도로 보고된 Mac M4 Max의 8.15배 수치는 최적화 C의 2:1 축소 커널 단독 결과입니다.
H.264 전체 흐름의 별도 비교는 약 1.05배와 1.007배였으며, 이 수치는 Linux Rattle 결과가 아닙니다.

[실제 출력 GIF](assets/alpha-real-output.gif) · [입출력 및 차이맵](assets/alpha-sample-diff.png) · [측정 원자료](evidence/alpha-nv12-runs.csv)
