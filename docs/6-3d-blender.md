# 3D cartoons (Blender)

A 15 second test came out well this way. No long story has been made with it yet. To install Blender: `py -3.12 setup.py --blender`

## What worked

1. **Images:** Pixar-like images from Meta AI, all in one style. The character in a T-pose, objects on a white background.
2. **Image to 3D:** the free `microsoft/TRELLIS.2` page on Hugging Face, which gives a GLB model. Signed in, it makes about 2 models a day. Run one at a time.
3. **Skeleton and movement:** Adobe Mixamo (free, Adobe sign-in) for walking, stopping and gestures.
4. **Scene:** a wide Meta AI painting at the back, 3D ground and objects in front. Where there is no model, stand up a cut-out image.
5. **Render:** EEVEE with raytracing off. About 6 seconds per frame at 1080p without a graphics card.
6. **Shots:** 6 camera cuts in 15 seconds. Dialogue is filmed over the shoulder, so no lip sync is needed.

## What didn't work

- A character built from spheres and boxes: it looks very cheap.
- Realistic Poly Haven trees with a cartoon character: they don't match. With thousands of grass clumps, one frame took 10 minutes.
- Meshy: the model was good, but downloading it needs a paid plan.
- Mixamo has no face animation.

Show one frame first, then 10 to 15 seconds, then the whole video.
