#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import yaml
import rospy
from image_geometry import PinholeCameraModel

from core.get_cfg import *
from core.Implant import Implant

################################################################################
# VisualProcessing: Converts input images to detected objects
################################################################################
class VisualProcessing:

    # Initializer
    def __init__(self, semantic_seg_labels_file=None):

        # Get camera configuration
        caminfo = get_caminfo()
        cam_model = PinholeCameraModel()
        cam_model.fromCameraInfo(caminfo)
        self.projMat = cam_model.projectionMatrix()

        self.implant = Implant()

        # Get semantic segmenation labels
        self.semanticLabels = None
        if semantic_seg_labels_file is not None:
            with open(semantic_seg_labels_file, 'r') as stream:
                try:
                    tmp = yaml.safe_load(stream)
                    self.semanticLabels = dict((v,k) for k,v in tmp['static'].items())
                except yaml.YAMLError as exc:                    
                    rospy.logerr(f"VisualProcessing: exception loading semantic labels file {semantic_seg_labels_file}")
                    print(exc)


    # Convert image to objects
    def compute_obstacles(self, depth_image, gray_image = None, semanticImg = None, semanticMap = None):

        rospy.logerr("VisualProcessing::compute_obstacles() - Implementation Deprecated")

        # # Remove ground
        # if (semanticImg is not None) and (semanticMap is not None):
        #     image = self.clear_ground_pixels(depth_image, semanticImg, semanticMap)
        # else:
        #     image = depth_image

        # # Detect objects
        # objects, processed_img = self.detect_objects(image,
        #                                              semanticImg=semanticImg, 
        #                                              semanticMap=semanticMap)
        
        # # Crop depth image
        # if self.output_type == "depth":
        #     image = self.implant.get_implant_roi(image)
        #     image = (np.clip(image, 0, 20000) / 20000 * 255).astype(np.uint8)
        # # Crop processed image 
        # elif self.output_type == "processed":
        #     image = self.implant.get_implant_roi(processed_img)
        # # Full processed image
        # elif self.output_type == "processed_full":
        #     image = processed_img
        # # Place objects in crop
        # elif self.output_type == "objects":
        #     image = np.zeros((self.implant.implant_h, self.implant.implant_w), dtype=np.uint8)
        #     for obj in objects:
        #         uv, in_roi = self.implant.get_implant_coordinate(obj["objectPixel"])
        #         if in_roi:
        #             image[uv[1], uv[0]] = 255
        # # Draw objects on full image (instead of crop)            
        # elif self.output_type == "objects_full":
        #     image = np.zeros((self.implant.image_h, self.implant.image_w), dtype=np.uint8)
        #     for obj in objects:
        #         image[obj["objectPixel"][0]-10:obj["objectPixel"][0]+10, obj["objectPixel"][1]-10:obj["objectPixel"][1]+10] = 255
        # elif self.output_type == "gray":
        #     if gray_image is not None:
        #         image = self.implant.get_implant_roi(gray_image)
        #     else:
        #         image = np.zeros((self.implant.image_h, self.implant.image_w), dtype=np.uint8)
        # else:
        #     image = None

        # return image, objects


    def clear_ground_pixels(self, image, semanticImg, semanticMap):
        """
        Set ground pixels in image to zero, using the semantic image to find the ground pixels
        """

        # Find labels associated with ground
        ground_labels = [semanticMap[1][i] for i, x in enumerate(semanticMap[0]) if x == "ground"]

        # Create ground mask
        d = np.where(np.array(ground_labels)[:, None] == semanticImg.ravel())[1]
        ground_idx = np.unravel_index(d, semanticImg.shape)

        # Remove ground
        image_out = image.copy()
        image_out[ground_idx] = 0
        return image_out


    # TODO: add optional ability to filter out small connected objects
    def find_connected_objects(self, depth, semanticImg=None, maxDepth=3, kernel_size=20):
        """
        Find connected objects
        1. Create binary depth mask from non-zero depth values within the max depth range
        2. Apply morphology close / open to fill holes in the binary mask
        3. Find connected components
        4. Return the morphology mask and connected components

        Params:
            depth        (numpy array: uint16) depth image in units of millimeters
            maxDepth     (meters) max depth to process
            kernel_size  (pixels) kernel size of morphology operations
        """
        depth_thresh = maxDepth * 1000

        # Depth Mask from Thresholding
        depth_mask = np.zeros_like(depth, dtype=np.uint8)
        depth_mask[(depth > 0) & (depth <= depth_thresh)] = 255

        # Morphological Operations
        k = np.ones((kernel_size,kernel_size), np.uint8)
        processed_mask = cv2.morphologyEx(depth_mask, cv2.MORPH_CLOSE, k)
        processed_mask = cv2.morphologyEx(processed_mask, cv2.MORPH_OPEN, k)

        # Connected Components
        num_labels, cc_img = cv2.connectedComponents(processed_mask)

        # Object Positions & Distances
        objects = []
        for label in range(1, num_labels):

            # object idx
            # we want to use the depth mask rather than processed mask for the object
            # indexes because we are computing the average depth from these indexes
            # and don't want to involve out-of-range depth values
            idx = np.where((cc_img == label) & (depth_mask != 0))

            # object pixel
            mean_x = int(np.mean(idx[0]))
            mean_y = int(np.mean(idx[1]))
            pixel = np.array([mean_x, mean_y])

            # object distance
            dist = np.min(depth[idx])/1000.0

            # object position
            ray = np.asarray(self.projectPixelTo3dRay(pixel, self.projMat))
            position = ray*dist            

            # object area
            area = len(idx[0])

            # object type
            if (semanticImg is not None) and (self.semanticLabels is not None):
                unique = np.unique(semanticImg[idx], return_counts=True)
                typeId = unique[0][np.argmax(unique[1])]
                if typeId == 0:
                    obj_type = "unknown"
                else:
                    obj_type = self.semanticLabels[typeId]
            else:
                obj_type = "unknown"

            # add object
            objects.append({"objectPixel":pixel, "objectDist":dist, 
                            "objectPosition":position, "objectArea":area, "objectType":obj_type})

        return objects, processed_mask


    def projectPixelTo3dRay(self, uv_rect, P: PinholeCameraModel.projectionMatrix):
        """
        Deproject a pixel to its corresponding 3d ray
        """
        fx = P[0,0]
        fy = P[1,1]
        cx = P[0,2]
        cy = P[1,2]
        Tx = P[0,3]
        Ty = P[1,3]
        ray = [(uv_rect[0] - cx - Tx) / fx, (uv_rect[1] - cy - Ty) / fy, 1.0]
        return ray


    def project3dToPixel(self, xyz, P: PinholeCameraModel.projectionMatrix):
        """
        Project a 3d position to its corresponding pixel
        """
        fx = P[0,0]
        fy = P[1,1]
        cx = P[0,2]
        cy = P[1,2]
        Tx = P[0,3]
        Ty = P[1,3]
        uv_rect = [0, 0]
        uv_rect[0] = (fx*xyz[0] + Tx) / xyz[2] + cx
        uv_rect[1] = (fy*xyz[1] + Ty) / xyz[2] + cy
        return uv_rect

    
    # # return the image crop
    # def cropImg(self, img):
    #     img = self.implant.crop_to_roi(img)
    #     return img


