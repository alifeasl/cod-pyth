#!/bin/bash
# renders only the film frames used in the episode edit (see assemble_episode.py): 0-215, 278-503, 669-1079
cd "$(dirname "$0")"
S=${1:?output dir}
for R in "0 215" "278 503" "669 1079"; do set -- $R
  OUT=$S PCT=67 START=$1 END=$2 blender -b --python film.py -- --anim 2>&1 | grep -E "Error:|Traceback"
done
