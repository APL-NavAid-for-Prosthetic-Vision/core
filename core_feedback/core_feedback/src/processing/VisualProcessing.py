#!/usr/bin/env python

# Python Imports
import numpy as np
import cv2
import yaml


################################################################################
# VisualProcessing: Converts input images to detected objects
################################################################################
class VisualProcessing:


    # Initializer
    def __init__(self, projMat, implant_crop, thresh, kernel, output_type, 
                 semantic_seg_yaml):

        # Paramters
        self.projMat = projMat
        self.implant_crop = implant_crop
        self.thresh = thresh
        self.kernel = kernel
        self.output_type = output_type

        # Get semantic segmenation labels
        if semantic_seg_yaml is not None:
            with open(semantic_seg_yaml, 'r') as stream:
                try:
                    tmp = yaml.safe_load(stream)
                    self.semanticLabels = dict((v,k) for k,v in tmp['static'].items())
                except yaml.YAMLError as exc:
                    print(exc)
                    self.semanticLabels = None


    # Convert image to objects
    def process(self, image, gray_image = None, semanticImg = None, semanticMap = None):

        # Remove ground
        if (semanticImg is not None) and (semanticMap is not None):
            image = self.remove_ground(image, semanticImg, semanticMap)

        # Detect objects
        objects, processed_img = self.detect_objects(image,
                                                     semanticImg=semanticImg, 
                                                     semanticMap=semanticMap)
        
        # Crop depth image
        if self.output_type == "depth":
            image = self.implant_crop.get_implant_roi(image)
            image = (np.clip(image, 0, 20000) / 20000 * 255).astype(np.uint8)
        # Crop processed image 
        elif self.output_type == "processed":
            image = self.implant_crop.get_implant_roi(processed_img)
        # Full processed image
        elif self.output_type == "processed_full":
            image = processed_img
        # Place objects in crop
        elif self.output_type == "objects":
            image = np.zeros((self.implant_crop.implant_h, self.implant_crop.implant_w), dtype=np.uint8)
            for obj in objects:
                uv, in_crop = self.implant_crop.get_pixel_location_in_roi(obj["objectPixel"])
                if in_crop:
                    image[uv[0], uv[1]] = 255
        # Draw objects on full image (instead of crop)            
        elif self.output_type == "objects_full":
            image = np.zeros((self.implant_crop.image_h, self.implant_crop.image_w), dtype=np.uint8)
            for obj in objects:
                image[obj["objectPixel"][0]-10:obj["objectPixel"][0]+10, obj["objectPixel"][1]-10:obj["objectPixel"][1]+10] = 255
        elif self.output_type == "gray":
            if gray_image is not None:
                image = self.implant_crop.get_implant_roi(gray_image)
            else:
                image = np.zeros((self.implant_crop.image_h, self.implant_crop.image_w), dtype=np.uint8)
        else:
            image = None

        return image, objects


    # Remove ground pixels
    def remove_ground(self, image, semanticImg, semanticMap):

        # Find labels associated with ground
        ground_labels = [semanticMap[1][i] for i, x in enumerate(semanticMap[0]) if x == "ground"]

        # Create ground mask
        d = np.where(np.array(ground_labels)[:, None] == semanticImg.ravel())[1]
        ground_idx = np.unravel_index(d, semanticImg.shape)

        # Remove ground
        image_out = np.zeros_like(image)
        image_out.data = image.data
        image_out[ground_idx] = 0

        return image_out


    # Detect objects
    def detect_objects(self, depth, semanticImg = None, semanticMap = None ):

        # Thresholding
        img = np.zeros_like(depth, dtype=np.uint8)
        img[depth <= self.thresh*1000] = 255
        img[depth == 0] = 0
        img[depth > self.thresh*1000] = 0 

        # Morphological Operations
        k = np.ones((self.kernel,self.kernel),np.uint8)
        img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, k)
        processed_img = cv2.morphologyEx(img, cv2.MORPH_OPEN, k)

        # Connected Components
        num_labels, img = cv2.connectedComponents(processed_img)

        # Object Positions & Distances
        objects = []
        for label in range(1, num_labels):

            # object idx
            idx = np.where(np.logical_and(np.logical_and(img == label, depth != 0), 
                                        depth <= self.thresh*1000))

            # object pixel
            mean_x = int(np.mean(idx[0]))
            mean_y = int(np.mean(idx[1]))
            pixel = np.array([mean_x, mean_y])

            # object distance
            dist = np.min(depth[idx])/1000.0

            # object position
            ray = np.asarray(self.projectPixelTo3dRay(pixel, self.projMat))
            position = ray*dist

            # object type
            if (semanticImg is not None) and (semanticMap is not None) and \
            (self.semanticLabels is not None):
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
                            "objectPosition":position, "objectType":obj_type})

        return objects, processed_img


    # project pixel to a ray in 3d space
    def projectPixelTo3dRay(self, uv_rect, P = None):

        if P is None:
            P = self.projMat

        fx = P[0,0]
        fy = P[1,1]
        cx = P[0,2]
        cy = P[1,2]
        Tx = P[0,3]
        Ty = P[1,3]
        ray = [(uv_rect[0] - cx - Tx) / fx, (uv_rect[1] - cy - Ty) / fy, 1.0]
        return ray


    # project a 3d position onto a pixel
    def project3dToPixel(self, xyz, P = None):

        if P is None:
            P = self.projMat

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

    
    # return the image crop
    def cropImg(self, img):

        img = self.implant_crop.get_implant_roi(img)
        return img