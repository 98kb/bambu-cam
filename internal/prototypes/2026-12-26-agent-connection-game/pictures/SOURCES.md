# Camera pictures

All pictures come from the [Bambu Timelapse Dataset](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset) by Ali Abbas and community contributors (2025), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Revision `d53baa782e6924d17cd1f689ab7272a479cbe3fc`. The licence was read in the dataset card on 2026-12-25.

Changes: one frame taken from each video and saved again as JPEG. `entry-level.webm` keeps each sixth frame, without sound, at 2 frames per second. The website also has an MP4 copy of it, for browsers that cannot play WebM.
On 2026-12-26, the name of the manufacturer was blurred on the print head and on the plate in `entry-level.jpg`, `entry-level.webm` and `failed-print.jpg`. The website uses these three.
The website must show this credit if it uses one of these pictures.

| File | Shows | Contributor | Video | Frame |
|---|---|---|---|---|
| `bright-chamber.jpg` | A bright chamber | Similar-Ad-1223 | `video_2024-10-30_20-18-33.mp4` | 240 |
| `dark-chamber.jpg` | A dark chamber and a black print | Similar-Ad-1223 | `video_2024-09-27_00-25-21.mp4` | 366 |
| `pale-print.jpg` | A pale print that fills the lower half | Similar-Ad-1223 | `video_2024-10-04_17-32-52.mp4` | 296 |
| `failed-print.jpg` | Loose strands on a failed print | v2thegreat | `video_2024-10-17_19-36-51.avi` | 90 |
| `entry-level.jpg` | Lower picture quality | v2thegreat | `video_2024-08-25_15-07-48.avi` | 168 |
| `entry-level.webm` | The same print, moving | v2thegreat | `video_2024-08-25_15-07-48.avi` | each sixth |

The videos are in `train/timelapses/<contributor>/`.
The dataset does not name the printer model of a video. The two files from v2thegreat are Motion JPEG in AVI at 1280x720, so they stand in for an entry-level camera. That they come from one is not confirmed.
No picture shows an A1 or A1 mini.
