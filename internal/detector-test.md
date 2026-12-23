# Detector test: Obico

Date: 2026-12-23. Result: **FAIL**. The detector found 9 of 13 failed prints (69%; the target is 80%). It gave a false alarm in 1 of 60 good prints (2%; the limit is 10%).

Decision: the owner accepted this detector on 2026-12-23, with the label "experimental".

- Model: `model-weights-5a6b1be1fa.onnx` from Obico, SHA-256 `0a6ebd8e30db...`, score limit 0.3.
- Method: `packaging/detector/replay.py` with the labels in `packaging/detector/prints.csv`. The labels were set by eye and committed before the detector ran. They are not changed after the run.
- An alert more than 10 pictures before the labeled start counts as a false alarm, not as a find.
- Good prints: Bambu Timelapse Dataset (CC BY 4.0). Failed prints: videos on YouTube, not redistributed here.
- Known printer models of the failed prints: X1C, P1S, P1P, H2D, H2S. There is no A1.
- The delay of an alert is not measured.
- The false alarm rate is for each timelapse of at most 300 pictures. A real print has more checks, and its second check sees almost the same picture, so it can have more false alarms.

## The four prints that did not count

These notes come from a look at the pictures after the run.

| Print | What happened | Judgment |
|---|---|---|
| V8U65ApTbro | Alert at frame 42, label at 72 | The label is wrong. Clear spaghetti is visible at frame 40. |
| qF_mLhNBFI8 | Alert at frame 6, label at 20 | Not clear. The picture is dark, with a few thin loose strands at the back of the bed. |
| S4PROdNXMkE | Alert at frame 246, label at 843 | A real false alarm, on a detailed model. It also alerted after the spaghetti started. |
| QGoRklrGQCA | No alert | Missed. The failure is one or two loose strands. It was doubtful before the run. |

With only the wrong label corrected, the result is 10 of 13 (77%), which is also below the target. In 12 of the 13 prints an alert came while the spaghetti was visible.

## Results

| Print | Label | Start | Pictures | First alert | Result |
|---|---|---|---|---|---|
| [C0YaGKZfqKU](https://www.youtube.com/watch?v=C0YaGKZfqKU) | spaghetti | 230 | 196 | 251 | found, 4 pictures after the start |
| [c3tglsLxzPk](https://www.youtube.com/watch?v=c3tglsLxzPk) | spaghetti | 92 | 173 | 117 | found, 25 pictures after the start |
| [G-LdPJ3jjlA](https://www.youtube.com/watch?v=G-LdPJ3jjlA) | spaghetti | 69 | 844 | 69 | found, 0 pictures after the start |
| [O1rkYqqqlfE](https://www.youtube.com/watch?v=O1rkYqqqlfE) | spaghetti | 22 | 33 | 26 | found, 4 pictures after the start |
| [Qbw6fwJKvkY](https://www.youtube.com/watch?v=Qbw6fwJKvkY) | spaghetti | 8 | 151 | 10 | found, 2 pictures after the start |
| [qF_mLhNBFI8](https://www.youtube.com/watch?v=qF_mLhNBFI8) | spaghetti | 20 | 79 | 6 | false alarm before the failure |
| [QGoRklrGQCA](https://www.youtube.com/watch?v=QGoRklrGQCA) | spaghetti | 864 | 999 |  | missed |
| [S4PROdNXMkE](https://www.youtube.com/watch?v=S4PROdNXMkE) | spaghetti | 843 | 860 | 246 | false alarm before the failure |
| [V8U65ApTbro](https://www.youtube.com/watch?v=V8U65ApTbro) | spaghetti | 72 | 401 | 42 | false alarm before the failure |
| [wGjJ_8njoEk](https://www.youtube.com/watch?v=wGjJ_8njoEk) | spaghetti | 772 | 320 | 771 | found, -1 pictures after the start |
| [ziysu1VSOF0](https://www.youtube.com/watch?v=ziysu1VSOF0) | spaghetti | 56 | 35 | 86 | found, 9 pictures after the start |
| [ktR_3TXsbvk](https://www.youtube.com/watch?v=ktR_3TXsbvk) | spaghetti | 330 | 266 | 332 | found, 2 pictures after the start |
| [Nmtet_r3Axw](https://www.youtube.com/watch?v=Nmtet_r3Axw) | spaghetti | 895 | 711 | 892 | found, -3 pictures after the start |
| [video_2023-09-24_20-08-52.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-09-24_20-08-52.mp4) | good |  | 275 |  | no alarm |
| [video_2023-09-27_23-59-44.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-09-27_23-59-44.mp4) | good |  | 115 |  | no alarm |
| [video_2023-09-30_13-12-39.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-09-30_13-12-39.mp4) | good |  | 186 |  | no alarm |
| [video_2023-10-03_02-27-15.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-03_02-27-15.mp4) | good |  | 201 |  | no alarm |
| [video_2023-10-06_02-26-26.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-06_02-26-26.mp4) | good |  | 286 | 15 | false alarm |
| [video_2023-10-08_04-08-23.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-08_04-08-23.mp4) | good |  | 79 |  | no alarm |
| [video_2023-10-22_02-56-06.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-22_02-56-06.mp4) | good |  | 254 |  | no alarm |
| [video_2023-10-25_23-50-03.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-25_23-50-03.mp4) | good |  | 189 |  | no alarm |
| [video_2023-10-30_20-07-26.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-10-30_20-07-26.mp4) | good |  | 192 |  | no alarm |
| [video_2023-11-05_11-44-05.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-11-05_11-44-05.mp4) | good |  | 32 |  | no alarm |
| [video_2023-11-19_23-00-07.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-11-19_23-00-07.mp4) | good |  | 120 |  | no alarm |
| [video_2023-12-06_23-19-54.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2023-12-06_23-19-54.mp4) | good |  | 147 |  | no alarm |
| [video_2024-06-30_21-46-59.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2024-06-30_21-46-59.mp4) | good |  | 42 |  | no alarm |
| [video_2024-12-25_00-50-45.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Borillion/video_2024-12-25_00-50-45.mp4) | good |  | 175 |  | no alarm |
| [video_2024-08-18_23-19-33.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-18_23-19-33.mp4) | good |  | 55 |  | no alarm |
| [video_2024-08-24_17-49-48.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-24_17-49-48.mp4) | good |  | 18 |  | no alarm |
| [video_2024-08-27_05-41-22.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-27_05-41-22.mp4) | good |  | 110 |  | no alarm |
| [video_2024-08-30_03-30-24.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-30_03-30-24.mp4) | good |  | 105 |  | no alarm |
| [video_2024-08-30_19-14-25.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-30_19-14-25.mp4) | good |  | 27 |  | no alarm |
| [video_2024-08-31_18-45-29.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-08-31_18-45-29.mp4) | good |  | 26 |  | no alarm |
| [video_2024-09-01_16-21-29.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-01_16-21-29.mp4) | good |  | 256 |  | no alarm |
| [video_2024-09-03_02-35-58.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-03_02-35-58.mp4) | good |  | 90 |  | no alarm |
| [video_2024-09-03_21-26-00.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-03_21-26-00.mp4) | good |  | 30 |  | no alarm |
| [video_2024-09-04_15-53-15.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-04_15-53-15.mp4) | good |  | 86 |  | no alarm |
| [video_2024-09-22_11-02-47.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-22_11-02-47.mp4) | good |  | 23 |  | no alarm |
| [video_2024-09-23_20-15-35.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-09-23_20-15-35.mp4) | good |  | 23 |  | no alarm |
| [video_2024-10-04_04-17-52.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-04_04-17-52.mp4) | good |  | 259 |  | no alarm |
| [video_2024-10-13_22-26-56.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-13_22-26-56.mp4) | good |  | 11 |  | no alarm |
| [video_2024-10-17_04-29-01.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-17_04-29-01.mp4) | good |  | 269 |  | no alarm |
| [video_2024-10-23_21-20-00.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-23_21-20-00.mp4) | good |  | 237 |  | no alarm |
| [video_2024-10-29_02-01-16.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-29_02-01-16.mp4) | good |  | 201 |  | no alarm |
| [video_2024-10-31_19-28-32.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-10-31_19-28-32.mp4) | good |  | 160 |  | no alarm |
| [video_2024-11-16_06-04-57.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-11-16_06-04-57.mp4) | good |  | 39 |  | no alarm |
| [video_2024-11-24_22-51-15.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-11-24_22-51-15.mp4) | good |  | 33 |  | no alarm |
| [video_2024-11-28_22-15-49.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-11-28_22-15-49.mp4) | good |  | 33 |  | no alarm |
| [video_2024-12-02_01-37-37.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-12-02_01-37-37.mp4) | good |  | 194 |  | no alarm |
| [video_2024-12-03_18-58-58.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-12-03_18-58-58.mp4) | good |  | 256 |  | no alarm |
| [video_2024-12-05_05-55-10.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-12-05_05-55-10.mp4) | good |  | 163 |  | no alarm |
| [video_2024-12-09_21-50-44.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-12-09_21-50-44.mp4) | good |  | 224 |  | no alarm |
| [video_2024-12-14_05-10-09.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2024-12-14_05-10-09.mp4) | good |  | 153 |  | no alarm |
| [video_2025-01-04_22-35-35.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2025-01-04_22-35-35.mp4) | good |  | 130 |  | no alarm |
| [video_2025-01-12_02-55-28.mp4](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/Similar-Ad-1223/video_2025-01-12_02-55-28.mp4) | good |  | 279 |  | no alarm |
| [video_2024-09-03_00-32-03.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-09-03_00-32-03.avi) | good |  | 123 |  | no alarm |
| [video_2024-09-13_19-20-47.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-09-13_19-20-47.avi) | good |  | 297 |  | no alarm |
| [video_2024-09-25_18-32-24.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-09-25_18-32-24.avi) | good |  | 31 |  | no alarm |
| [video_2024-09-27_14-50-51.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-09-27_14-50-51.avi) | good |  | 300 |  | no alarm |
| [video_2024-09-28_21-33-12.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-09-28_21-33-12.avi) | good |  | 121 |  | no alarm |
| [video_2024-10-04_21-52-02.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-10-04_21-52-02.avi) | good |  | 300 |  | no alarm |
| [video_2024-10-05_19-44-16.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-10-05_19-44-16.avi) | good |  | 290 |  | no alarm |
| [video_2024-10-06_21-37-55.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-10-06_21-37-55.avi) | good |  | 49 |  | no alarm |
| [video_2024-10-18_17-40-56.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-10-18_17-40-56.avi) | good |  | 112 |  | no alarm |
| [video_2024-11-04_03-01-32.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-04_03-01-32.avi) | good |  | 294 |  | no alarm |
| [video_2024-11-14_17-46-28.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-14_17-46-28.avi) | good |  | 70 |  | no alarm |
| [video_2024-11-15_02-10-51.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-15_02-10-51.avi) | good |  | 79 |  | no alarm |
| [video_2024-11-16_15-21-06.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-16_15-21-06.avi) | good |  | 27 |  | no alarm |
| [video_2024-11-19_06-35-53.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-19_06-35-53.avi) | good |  | 92 |  | no alarm |
| [video_2024-11-24_15-46-07.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-11-24_15-46-07.avi) | good |  | 122 |  | no alarm |
| [video_2024-12-01_15-18-36.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-12-01_15-18-36.avi) | good |  | 291 |  | no alarm |
| [video_2024-12-05_00-58-55.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-12-05_00-58-55.avi) | good |  | 289 |  | no alarm |
| [video_2024-12-07_19-51-28.avi](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset/resolve/main/train/timelapses/v2thegreat/video_2024-12-07_19-51-28.avi) | good |  | 44 |  | no alarm |

Failed prints found: 9 of 13. Good prints with a false alarm: 1 of 60.

FAIL
