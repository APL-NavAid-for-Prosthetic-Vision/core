import numpy as np
import cv2
import math
from math import log10
import os, sys

from core.utility import *
from sensor_msgs.msg import CameraInfo


################################################################################
# Stores patient parameters
# Crops image efficiently to region of interest
################################################################################
class Implant:
    '''
    Implant Info:

    Argus System
      A2E14 Camera Input Resolution: 640x480 (NTSC)

    Argus II System

      A2E16 Camera Input Resolution: 640x480
      Patient Offset:  units of input image pixels

      Lens FOV:
        66.4 deg horizontal
        49.4 deg vertical

      Patient FOV:
        18 deg horizontal
        11 deg vertical

      Patient Output Image Size: 10x6
    '''

    # Initializer
    def __init__(self, user_cfg, caminfo: CameraInfo):
        self.set_cfg(user_cfg, caminfo)


    def set_cfg(self, user_cfg, caminfo):

        # physical implant parameters
        self.implant_w = user_cfg['implant']['width']
        self.implant_h = user_cfg['implant']['height']
        # field of view mapped to the physical implant in degrees
        self.implant_fov_w = user_cfg['implant']['fov_w']
        self.implant_fov_h = user_cfg['implant']['fov_h']

        # patient-specific FOV offset parameters
        #  x/y offset:  FOV offset from center of input image (pixels)
        #  rotation:    FOV rotation (degrees, positive direction = counter-clockwise)
        self.patient_fov_offset_x = user_cfg['implant']['patient_offset_x']
        self.patient_fov_offset_y = user_cfg['implant']['patient_offset_y']
        self.patient_rotation = user_cfg['implant']['patient_rotation']

        # camera input image parameters
        self.image_w = caminfo.width
        self.image_h = caminfo.height
    
        # computed parameters
        
        # FOV of input image
        self.image_fov_w = np.rad2deg(2 * np.arctan2(caminfo.width, 2 * caminfo.P[0]))
        self.image_fov_h = np.rad2deg(2 * np.arctan2(caminfo.height, 2 * caminfo.P[5]))

        # Crop width / height
        self.implant_roi_w = int((self.implant_fov_w / self.image_fov_w) * self.image_w)
        self.implant_roi_h = int((self.implant_fov_h / self.image_fov_h) * self.image_h)

        # Minimum square crop to contain crop region (despite rotation angle)
        self.square_crop_size = int(math.ceil(math.sqrt(self.implant_roi_w ** 2 + self.implant_roi_h ** 2)))
        self.square_crop_size += self.square_crop_size % 2  # round up to an even number

        # set max / min offsets to keep entire implant ROI within the input image
        self.max_offset_x = int(math.floor((self.image_w - self.square_crop_size) / 2))
        self.min_offset_x = -self.max_offset_x
        self.max_offset_y = int(math.floor((self.image_h - self.square_crop_size) / 2))
        self.min_offset_y = -self.max_offset_y

        # padding
        self.padding = self.square_crop_size / 2 - (self.image_w / 2 - self.max_offset_x)

        # center
        self.patient_offset_x = self.patient_fov_offset_x * (self.image_w / self.image_fov_w)
        self.patient_offset_y = self.patient_fov_offset_y * (self.image_h / self.image_fov_h)
        self.u_center = int(self.image_w/2 + self.patient_offset_x + self.padding)
        self.v_center = int(self.image_h/2 + self.patient_offset_y + self.padding)

        # rotation matrix
        self.rotMat = cv2.getRotationMatrix2D((self.u_center, self.v_center), -self.patient_rotation, 1)

        # square region of interest in image
        self.roi_tl_x = int(self.u_center - self.square_crop_size/2)
        self.roi_tl_y = int(self.v_center - self.square_crop_size/2)
        self.roi_br_x = int(self.roi_tl_x + self.square_crop_size)
        self.roi_br_y = int(self.roi_tl_y + self.square_crop_size)

        # crop in rotated image
        self.crop_rot_img_tl_x = int((self.image_w - self.implant_roi_w) / 2)
        self.crop_rot_img_tl_y = int((self.image_h - self.implant_roi_h) / 2)
        self.crop_rot_img_br_x = int(self.crop_rot_img_tl_x + self.implant_roi_w - 1)
        self.crop_rot_img_br_y = int(self.crop_rot_img_tl_y + self.implant_roi_h - 1)

        # crop in rotated square region of interest
        self.crop_rot_roi_tl_x = int((self.square_crop_size - self.implant_roi_w) / 2)
        self.crop_rot_roi_tl_y = int((self.square_crop_size - self.implant_roi_h) / 2)
        self.crop_rot_roi_br_x = int(self.crop_rot_roi_tl_x + self.implant_roi_w)
        self.crop_rot_roi_br_y = int(self.crop_rot_roi_tl_y + self.implant_roi_h)


    # Return square region of interest bounds
    def get_roi_bounds(self):
        return [self.roi_tl_x, self.roi_tl_y, self.roi_br_x, self.roi_br_y]


    # Check if pixel is inside image
    def in_img(self, u, v):

        # If outside crop region
        if (u < 0 or u > self.image_w or
            v < 0 or v > self.image_h):
            return False
        # If inside crop region
        else:
            return True


    # Check if pixel is inside crop
    def in_crop(self, u, v):

        pixel = np.array([u, v, 1])
        pixel = np.dot(self.rotMat, pixel)

        # If outside crop region
        if (pixel[0] < self.crop_rot_img_tl_x or pixel[0] > self.crop_rot_img_br_x or
            pixel[1] < self.crop_rot_img_tl_y or pixel[1] > self.crop_rot_img_br_y):
            return False
        # If inside crop region
        else:
            return True


    # Find closest point on line segement [A,B] to point P
    def closest_on_line_seg(self, P, A, B):
        v = B[0] - A[0], B[1] - A[1]
        u = A[0] - P[0], A[1] - P[1]
        vu = v[0] * u[0] + v[1] * u[1]
        vv = v[0] ** 2 + v[1] ** 2
        t = -vu / vv
        if (t >= 0 and t <= 1):
            return ((1-t)*A + t*B)
        else:
            g0 = np.linalg.norm(A - P)
            g1 = np.linalg.norm(B - P)
            if g0 < g1:
                return A
            else:
                return B


    def closest_on_rect(self, P, TL, TR, BR, BL):

        # find closest point on each side of the rectangle
        points = np.zeros((2, 4))
        points[:, 0] = self.closest_on_line_seg(P, TL, TR)
        points[:, 1] = self.closest_on_line_seg(P, TR, BR)
        points[:, 2] = self.closest_on_line_seg(P, BR, BL)
        points[:, 3] = self.closest_on_line_seg(P, BL, TL)

        # calculate distance of each closest point
        dists = np.linalg.norm(points - np.expand_dims(P, axis=-1), axis=0)

        # return closest point 
        return points[:, np.argmin(dists)].astype(int)


    def closest_on_crop(self, P):
        TL = np.array([self.crop_rot_img_tl_x, self.crop_rot_img_tl_y])
        TR = np.array([self.crop_rot_img_br_x, self.crop_rot_img_tl_y])
        BR = np.array([self.crop_rot_img_br_x, self.crop_rot_img_br_y])
        BL = np.array([self.crop_rot_img_tl_x, self.crop_rot_img_br_y])
        P = np.array([P[0], P[1], 1])
        P = np.dot(self.rotMat, P)
        P = P[:2]
        point = self.closest_on_rect(P, TL, TR, BR, BL)
        final_point = [0, 0]
        final_point[1] = int((point[0] - self.crop_rot_img_tl_x)/(self.crop_rot_img_br_x - self.crop_rot_img_tl_x) * (self.implant_w-1))
        final_point[0] = int((point[1] - self.crop_rot_img_tl_y)/(self.crop_rot_img_br_y - self.crop_rot_img_tl_y) * (self.implant_h-1))
        return final_point


    # Crop image according to patient parameters
    def get_implant_roi(self, input_frame):
        # Extract the rectangular implant ROI
        #  1. extract a square ROI
        #  2. rotate square ROI
        #  3. crop final rectangular ROI from rotated ROI

        # Verify image size
        rows, cols = input_frame.shape[0:2]
        if cols != self.image_w or rows != self.image_h:
            utility.print_error("WARNING: ImplantInterface::get_implant_roi() - size of input frame ({}x{}) doesn't match configured input image size ({}x{})".format(
                cols, rows, self.image_w, self.image_h))

        # if max offset allows FOV to leave the image boundary, then add black border padding
        # to the input image equal to the amount of potential FOV overhang
        #  NOTE: if min/max offset is defined to keep the entire implant ROI within the input image,
        #        then padding should compute to zero
        if self.padding > 0:
            input_frame = cv2.copyMakeBorder(input_frame, self.padding, self.padding, self.padding, self.padding, cv2.BORDER_CONSTANT, value=0)
        elif self.padding < 0:
            utility.print_error("WARNING: ImplantInterface::get_implant_roi: invalid padding value, setting no padding")
            padding = 0

        # Extract square ROI
        roi_square = input_frame[self.roi_tl_y:self.roi_br_y, 
                                 self.roi_tl_x:self.roi_br_x]

        # Rotate square ROI
        rotated_roi = utility.cv2_rotate(roi_square, -self.patient_rotation)

        # Crop final rectangular ROI from rotated ROI
        implant_roi = rotated_roi[self.crop_rot_roi_tl_y:self.crop_rot_roi_br_y, 
                                  self.crop_rot_roi_tl_x:self.crop_rot_roi_br_x]

        # Downsample crop to implant resolution
        implant_roi = cv2.resize(implant_roi, (self.implant_w, self.implant_h), interpolation=cv2.INTER_AREA)

        return implant_roi


    # Get pixel location in implant roi
    def get_pixel_location_in_roi(self, uv):

        pixel = np.array([uv[0], uv[1], 1])
        pixel = np.dot(self.rotMat, pixel)
        u = int((pixel[0] - self.crop_rot_img_tl_y) / (self.crop_rot_img_br_y - self.crop_rot_img_tl_y) * self.implant_h)
        v = int((pixel[1] - self.crop_rot_img_tl_x) / (self.crop_rot_img_br_x - self.crop_rot_img_tl_x) * self.implant_w)

        if (u >= 0 and u < self.implant_h and v >= 0 and v < self.implant_w):
            return (u,v), True
        else:
            return (u,v), False


    # returns a rectangle defining the FOV window in pixel coordinates
    #  frame_size       (num_rows, num_cols)
    #  border_shrink    shrinks the fov by the specified number of pixels [units: implant pixels]
    #                   Note: a negative value will grow the FOV border
    def get_implant_roi_rect(self, frame_size, border_shrink=0.):
        rows, cols = frame_size

        if cols != self.image_w or rows != self.image_h:
            print("Implant::get_implant_roi_rect(): WARNING: size of input frame ({}x{}) doesn't match configured input image size ({}x{})".format(
                cols, rows, self.image_w, self.image_h))

        # fov rotation
        T = skimage.transform.SimilarityTransform(rotation=self.patient_rotation*math.pi/180.)
        rot = T.params[0:2, 0:2]

        R = utility.Rectangle()
        R.ctr[0] = cols/2. + self.patient_offset_x
        R.ctr[1] = rows/2. + self.patient_offset_y
        R.axis[0] = np.dot(rot, [1., 0.])
        R.axis[1] = np.dot(rot, [0., 1.])
        # scale the high-res fov extent by the same ratio that the 10x6 fov was scaled
        R.extent[0] = (self.implant_roi_w / 2.) * (10. - 2. * border_shrink) / 10.
        R.extent[1] = (self.implant_roi_h / 2.) * (6. - 2. * border_shrink) / 6.
        return R


    # Draw ROI on image, used for debugging purposes
    def outline_implant_roi_on_image(self, image):

        roi_rect = self.get_implant_roi_rect(image.shape[0:2])

        v1 = roi_rect.ctr + roi_rect.axis[0] * roi_rect.extent[0] \
            + roi_rect.axis[1] * roi_rect.extent[1]
        v2 = roi_rect.ctr + roi_rect.axis[0] * roi_rect.extent[0] \
            - roi_rect.axis[1] * roi_rect.extent[1]
        v3 = roi_rect.ctr - roi_rect.axis[0] * roi_rect.extent[0] \
            - roi_rect.axis[1] * roi_rect.extent[1]
        v4 = roi_rect.ctr - roi_rect.axis[0] * roi_rect.extent[0] \
            + roi_rect.axis[1] * roi_rect.extent[1]
        vertices = np.array([v1, v2, v3, v4], dtype=np.int32)
        vertices = vertices.reshape((-1, 1, 2))

        cv2.polylines(image, [vertices], True, (0, 255, 255), 2)
        return image
