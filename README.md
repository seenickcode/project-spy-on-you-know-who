# Santa Cam

A motion-triggered webcam recorder that makes everything look like an 80s home movie. Built by a parent and a 9-year-old to spy on you-know-who.

![Santa Cam demo](demo/santa-cam-commercial.gif)

## Run it

You need a Mac with a webcam, Google Chrome and Python 3.

1. Download or clone this repo.
2. Double-click `start.command`, or run `python3 server.py` in the folder.
3. Allow the camera, point it at the tree and press **Start watching**.

You get 5 seconds to leave the room before the screen goes black.

## What it does

- Starts recording when something moves, and keeps up to about 8 seconds from before the movement.
- Ignores twinkling tree lights: drag over them, or press **Find them for me**.
- Saves clips to the `clips` folder on your Mac. Nothing is uploaded.

The Santa in the demo is a cartoon fed through a fake webcam. The app is real.
