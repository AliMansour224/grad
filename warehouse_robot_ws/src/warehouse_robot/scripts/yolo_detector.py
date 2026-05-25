#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from vision_msgs.msg import Detection2D, Detection2DArray, ObjectHypothesisWithPose
from cv_bridge import CvBridge
import cv2
import numpy as np
import torch
import time

class YOLODetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # Parameters
        self.declare_parameter('model_path', 'yolov8n.pt')  # Default to nano model
        self.declare_parameter('confidence_threshold', 0.5)
        self.declare_parameter('nms_threshold', 0.4)
        self.declare_parameter('image_topic', '/camera/image_raw')
        self.declare_parameter('camera_info_topic', '/camera/camera_info')
        self.declare_parameter('detections_topic', '/yolo/detections')
        self.declare_parameter('debug_image_topic', '/yolo/debug_image')
        self.declare_parameter('classes_file', '')  # Optional: path to classes.txt
        self.declare_parameter('use_gpu', True)
        self.declare_parameter('input_width', 640)
        self.declare_parameter('input_height', 640)

        # Get parameters
        self.model_path = self.get_parameter('model_path').get_parameter_value().string_value
        self.confidence_threshold = self.get_parameter('confidence_threshold').get_parameter_value().double_value
        self.nms_threshold = self.get_parameter('nms_threshold').get_parameter_value().double_value
        self.image_topic = self.get_parameter('image_topic').get_parameter_value().string_value
        self.camera_info_topic = self.get_parameter('camera_info_topic').get_parameter_value().string_value
        self.detections_topic = self.get_parameter('detections_topic').get_parameter_value().string_value
        self.debug_image_topic = self.get_parameter('debug_image_topic').get_parameter_value().string_value
        self.classes_file = self.get_parameter('classes_file').get_parameter_value().string_value
        self.use_gpu = self.get_parameter('use_gpu').get_parameter_value().bool_value
        self.input_width = self.get_parameter('input_width').get_parameter_value().integer_value
        self.input_height = self.get_parameter('input_height').get_parameter_value().integer_value

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Load YOLO model
        self.get_logger().info(f'Loading YOLO model from {self.model_path}')
        try:
            # Try to load with torch hub (requires internet first time)
            self.model = torch.hub.load('ultralytics/yolov5', 'custom',
                                      path=self.model_path,
                                      force_reload=False)

            # Alternative: Load directly if you have the .pt file locally
            # self.model = torch.jit.load(self.model_path)

        except Exception as e:
            self.get_logger().error(f'Failed to load YOLO model: {e}')
            self.get_logger().info('Falling back to downloading yolov8n.pt from ultralytics')
            from ultralytics import YOLO
            self.model = YOLO('yolov8n.pt')  # Will download if not present

        # Set model parameters
        self.model.conf = self.confidence_threshold  # NMS confidence threshold
        self.model.iou = self.nms_threshold          # NMS IoU threshold
        self.model.classes = None                    # None for all classes, or specify list

        # Use GPU if available and requested
        if self.use_gpu and torch.cuda.is_available():
            self.model.to('cuda')
            self.get_logger().info('Using GPU for YOLO inference')
        else:
            self.model.to('cpu')
            self.get_logger().info('Using CPU for YOLO inference')

        # Load class names if provided
        if self.classes_file:
            try:
                with open(self.classes_file, 'r') as f:
                    self.classes = [line.strip() for line in f.readlines()]
                self.get_logger().info(f'Loaded {len(self.classes)} custom classes')
            except Exception as e:
                self.get_logger().warn(f'Could not load classes file: {e}')
                self.classes = self.model.names if hasattr(self.model, 'names') else []
        else:
            self.classes = self.model.names if hasattr(self.model, 'names') else []

        # Publishers
        self.detections_pub = self.create_publisher(
            Detection2DArray,
            self.detections_topic,
            10
        )

        self.debug_image_pub = self.create_publisher(
            Image,
            self.debug_image_topic,
            10
        )

        # Subscribers
        self.image_sub = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            10
        )

        self.camera_info_sub = self.create_subscription(
            CameraInfo,
            self.camera_info_topic,
            self.camera_info_callback,
            10
        )

        # Store latest camera info for 3D detection (if needed)
        self.camera_info = None

        self.get_logger().info('YOLO Detector node initialized')

    def camera_info_callback(self, msg):
        self.camera_info = msg

    def image_callback(self, msg):
        try:
            # Convert ROS Image to OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as e:
            self.get_logger().error(f'Could not convert image: {e}')
            return

        # Run YOLO detection
        start_time = time.time()
        results = self.model(cv_image, size=self.input_width)  # Adjust size as needed
        inference_time = time.time() - start_time

        # Process results
        detections_array = Detection2DArray()
        detections_array.header = msg.header

        # Extract detections from results
        # For YOLOv5 from torch hub
        if hasattr(results, 'xyxy'):
            # Results format: [x1, y1, x2, y2, confidence, class]
            detections = results.xyxy[0].cpu().numpy()  # First batch
        else:
            # For Ultralytics YOLOv8 format
            detections = results[0].boxes.data.cpu().numpy()

        # Convert to ROS detection messages
        for det in detections:
            x1, y1, x2, y2, conf, cls = det

            # Skip if confidence below threshold
            if conf < self.confidence_threshold:
                continue

            # Create detection message
            detection = Detection2D()

            # Bounding box center and size
            detection.bbox.center.position.x = (x1 + x2) / 2.0
            detection.bbox.center.position.y = (y1 + y2) / 2.0
            detection.bbox.size.x = x2 - x1
            detection.bbox.size.y = y2 - y1

            # Object hypothesis
            hypothesis = ObjectHypothesisWithPose()
            hypothesis.id = int(cls)

            # Get class name
            if int(cls) < len(self.classes):
                hypothesis.class_id = self.classes[int(cls)]
            else:
                hypothesis.class_id = str(int(cls))

            hypothesis.score = float(conf)
            detection.results.append(hypothesis)

            detections_array.detections.append(detection)

        # Publish detections
        self.detections_pub.publish(detections_array)

        # Publish debug image with bounding boxes
        try:
            # Render results on image
            rendered_img = np.squeeze(results.render())
            debug_img_msg = self.bridge.cv2_to_imgmsg(rendered_img, encoding='bgr8')
            debug_img_msg.header = msg.header
            self.debug_image_pub.publish(debug_img_msg)
        except Exception as e:
            self.get_logger().warn(f'Could not publish debug image: {e}')

        # Log performance occasionally
        if int(time.time()) % 5 == 0:  # Every 5 seconds
            self.get_logger().info(f'YOLO detection: {len(detections_array.detections)} objects, '
                                 f'{inference_time*1000:.1f}ms inference')

def main(args=None):
    rclpy.init(args=args)
    yolo_detector = YOLODetector()
    rclpy.spin(yolo_detector)
    yolo_detector.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()