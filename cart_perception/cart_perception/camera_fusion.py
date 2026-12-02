"""Camera + LiDAR fusion (MVP).

Projects every LiDAR track into the colour camera image, so each obstacle gets an image box, and
draws them for people to look at. An optional camera detector (RF-DETR) labels the tracks it overlaps
("person", "bicycle", ...). LiDAR tracks are never dropped when the camera disagrees or sees nothing
(at night the passive camera sees little; the LiDAR still works).

Publishes
    /perception/detections_2d    vision_msgs/Detection2DArray (LiDAR tracks projected, plus labels)
    /perception/image_annotated  sensor_msgs/Image (rgb8)

Parameter detector: "none" (default) or "rfdetr" (needs `pip install rfdetr`; Apache-2.0 sizes only).
The RF-DETR path has not been run in this repo yet; the simulated people are simple shapes that a
detector trained on real photos won't recognise, so in simulation the LiDAR does the detecting.
"""
import math

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from vision_msgs.msg import Detection2D, Detection2DArray, Detection3DArray, ObjectHypothesisWithPose

from cart_perception import core

try:
    from PIL import Image as PILImage, ImageDraw
except ImportError:  # pragma: no cover
    PILImage = None


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


class CameraFusion(Node):
    def __init__(self):
        super().__init__("camera_fusion")
        for name, default in (("cam_x", 0.312), ("cam_y", 0.0), ("cam_z", 0.44), ("hfov", math.radians(69)),
                              ("width", 640), ("height", 360), ("detector", "none"), ("detector_every", 5),
                              ("max_range", 12.0)):
            self.declare_parameter(name, default)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.cam = (g("cam_x"), g("cam_y"), g("cam_z"))
        self.K = core.intrinsics(g("width"), g("height"), g("hfov"))
        self.tracks = None
        self.labels = {}       # track id -> (class, score) from the camera detector
        self.frame = 0
        self.model = None
        if g("detector") == "rfdetr":
            try:
                from rfdetr import RFDETRNano  # Apache-2.0
                self.model = RFDETRNano()
                self.get_logger().info("RF-DETR Nano loaded")
            except Exception as e:  # noqa: BLE001
                self.get_logger().warn(f"RF-DETR not available ({e}); LiDAR-only boxes")
        self.det_pub = self.create_publisher(Detection2DArray, "/perception/detections_2d", 10)
        self.img_pub = self.create_publisher(Image, "/perception/image_annotated", 2)
        self.create_subscription(Detection3DArray, "/perception/obstacles", self._tracks, 10)
        self.create_subscription(Image, "/camera/image", self._image, qos_profile_sensor_data)

    def _tracks(self, msg):
        self.tracks = msg

    def _camera_detections(self, pil):
        try:
            dets = self.model.predict(pil, threshold=0.5)
            names = getattr(self.model, "class_names", None) or {}
            return [((float(b[0]), float(b[1]), float(b[2]), float(b[3])),
                     names.get(int(c), str(int(c))) if isinstance(names, dict) else str(int(c)), float(s))
                    for b, c, s in zip(dets.xyxy, dets.class_id, dets.confidence)]
        except Exception as e:  # noqa: BLE001
            self.get_logger().warn(f"detector failed: {e}", throttle_duration_sec=10.0)
            return []

    def _image(self, img):
        if PILImage is None or img.encoding not in ("rgb8", "bgr8"):
            return
        self.frame += 1
        pil = PILImage.frombytes("RGB", (img.width, img.height), bytes(img.data))
        if img.encoding == "bgr8":
            b, g_, r = pil.split()
            pil = PILImage.merge("RGB", (r, g_, b))
        boxes = []
        if self.tracks is not None:
            for d in self.tracks.detections:
                x, y = d.bbox.center.position.x, d.bbox.center.position.y
                if math.hypot(x, y) > self.get_parameter("max_range").value:
                    continue
                cls = d.results[0].hypothesis.class_id if d.results else "obstacle"
                width = max(d.bbox.size.y, 0.45 if cls == "moving" else 0.0)  # legs are narrower than a person
                box = core.project_box(x, y, width, self.cam, self.K)
                if box is None or box[2] < 0 or box[0] > img.width:
                    continue
                boxes.append((d.id, box, cls, math.hypot(x, y)))
        if self.model is not None and self.frame % self.get_parameter("detector_every").value == 0:
            cam = self._camera_detections(pil)
            for tid, box, _, _ in boxes:
                best = max(cam, key=lambda c: iou(box, c[0]), default=None)
                if best and iou(box, best[0]) > 0.3:
                    self.labels[tid] = (best[1], best[2])
        out = Detection2DArray()
        out.header = img.header
        draw = ImageDraw.Draw(pil)
        for tid, (u0, v0, u1, v1), cls, rng in boxes:
            label, score = self.labels.get(tid, (cls, 1.0))
            d = Detection2D()
            d.header, d.id = img.header, tid
            d.bbox.center.position.x, d.bbox.center.position.y = (u0 + u1) / 2, (v0 + v1) / 2
            d.bbox.size_x, d.bbox.size_y = u1 - u0, v1 - v0
            h = ObjectHypothesisWithPose()
            h.hypothesis.class_id, h.hypothesis.score = label, score
            d.results.append(h)
            out.detections.append(d)
            color = (255, 110, 30) if cls == "moving" else (60, 160, 255)
            draw.rectangle([u0, v0, u1, v1], outline=color, width=2)
            draw.text((max(u0, 2) + 2, max(v0, 2) + 2), f"#{tid} {label} {rng:.1f}m", fill=color)
        self.det_pub.publish(out)
        ann = Image()
        ann.header, ann.height, ann.width, ann.encoding = img.header, img.height, img.width, "rgb8"
        ann.step = img.width * 3
        ann.data = pil.tobytes()
        self.img_pub.publish(ann)


def main():
    rclpy.init()
    rclpy.spin(CameraFusion())
