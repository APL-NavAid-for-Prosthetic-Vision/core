import numpy as np
import cv2
import math
from math import log10
import os, sys
# import skimage.transform

path = os.path.join(os.path.dirname(__file__), '../')
sys.path.insert(0, path)
import scripts.utility

class ImplantCrop:
    '''
    ImplantCrop Info:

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

    def __init__(self, cfg):

        self.cfg = cfg

        # resolution of the physical implant
        self.implant_w = cfg["implant_pixel_w"]
        self.implant_h = cfg["implant_pixel_h"]

        # field of view of input image in degrees
        self.image_fov_w = cfg["image_fov_w"]
        self.image_fov_h = cfg["image_fov_h"]

        # field of view mapped to the physical implant in degrees
        self.implant_fov_w = cfg["implant_fov_w"]
        self.implant_fov_h = cfg["implant_fov_h"]

        # patient-specific offset parameters
        #  x/y offset:  input image pixels
        #  rotation:    degrees counter-clockwise rotation of patient ROI box
        #self.patient_offset_x = cfg.IMPLANT.PATIENT_OFFSET_X
        #self.patient_offset_y = cfg.IMPLANT.PATIENT_OFFSET_Y
        self.patient_rotation = cfg["implant_rot"]

        # # specifying change in fov per patient offset value enables
        # # automatically rescaling for different combinations of input image
        # # sizes and lens FOVs
        # self.fov_per_patient_offset_w = cfg.IMPLANT.FOV_PER_UNIT_OFFSET_W
        # self.fov_per_patient_offset_h = cfg.IMPLANT.FOV_PER_UNIT_OFFSET_H

        # If fixed object size is enabled then detected objects are
        # represented by an ellipse of fixed radius regardless of the object size
        self.use_fixed_size_obj = True
        self.obj_fixed_size_implant_units_x = 2
        self.obj_fixed_size_implant_units_y = 2

        # dynamic recorrect only applies when fixed object size is disabled;
        # its purpose is to rescale objects to better fit the implant FOV by multiplying the
        # object size by the equation below; this equation makes objects smaller than FOV become
        # bigger and objects larger than the FOV become smaller.
        #
        #     new_obj_size = -log(A*obj_size) + B
        #
        self.dynamic_sizing_recorrect   = True
        self.dynamic_a                  = 0.6
        self.dynamic_b                  = 0.7

        # these values are dependent on the input image size, which must be
        # initialized after creating this class
        self.image_w = None
        self.image_h = None
        self.implant_roi_w = None
        self.implant_roi_h = None
        self.square_crop_size = None
        self.max_offset_x = None
        self.min_offset_x = None
        self.max_offset_y = None
        self.min_offset_y = None
        self.obj_fixed_size_image_units_x = None
        self.obj_fixed_size_image_units_y = None
        self.patient_offset_x = None
        self.patient_offset_y = None

    def set_input_image_size(self, w, h):

        self.image_w = w
        self.image_h = h
        self.implant_roi_w = int((self.implant_fov_w / self.image_fov_w) * self.image_w)
        self.implant_roi_h = int((self.implant_fov_h / self.image_fov_h) * self.image_h)
        #self.fov_w = int(self.input_fov_proportion_x * self.input_w)
        #self.fov_h = int(self.fov_w / self.input_fov_aspect_ratio)

        self.square_crop_size = int(math.ceil(math.sqrt(self.implant_roi_w ** 2 + self.implant_roi_h ** 2)))
        self.square_crop_size += self.square_crop_size % 2  # round up to an even number

        # set max / min offsets to keep entire implant ROI within the input image
        self.max_offset_x = int(math.floor((self.image_w - self.square_crop_size) / 2))
        self.min_offset_x = -self.max_offset_x
        self.max_offset_y = int(math.floor((self.image_h - self.square_crop_size) / 2))
        self.min_offset_y = -self.max_offset_y

        self.obj_fixed_size_image_units_x = self.implant_roi_w * self.obj_fixed_size_implant_units_x / self.implant_w
        self.obj_fixed_size_image_units_y = self.implant_roi_h * self.obj_fixed_size_implant_units_y / self.implant_h

        self.pixels_per_patient_offset_w = (self.image_w / self.image_fov_w) * self.fov_per_patient_offset_w
        self.pixels_per_patient_offset_h = (self.image_w / self.image_fov_w) * self.fov_per_patient_offset_h

        self.patient_offset_x = self.cfg.IMPLANT.PATIENT_OFFSET_X * self.pixels_per_patient_offset_w
        self.patient_offset_y = self.cfg.IMPLANT.PATIENT_OFFSET_Y * self.pixels_per_patient_offset_h

    def get_implant_roi(self, input_frame):

        # Extract the rectangular implant ROI
        #  1. extract a square ROI
        #  2. rotate square ROI
        #  3. crop final rectangular ROI from rotated ROI
        rows, cols = input_frame.shape[0:2]

        if cols != self.image_w or rows != self.image_h:
            utility.print_error("WARNING: ImplantInterface::get_implant_roi() - size of input frame ({}x{}) doesn't match configured input image size ({}x{})".format(
                cols, rows, self.image_w, self.image_h))

        # if max offset allows FOV to leave the image boundary, then add black border padding
        # to the input image equal to the amount of potential FOV overhang
        #  NOTE: if min/max offset is defined to keep the entire implant ROI within the input image,
        #        then padding should compute to zero
        padding = self.square_crop_size / 2 - (cols / 2 - self.max_offset_x)
        if padding > 0:
            input_frame = cv2.copyMakeBorder(input_frame, padding, padding, padding, padding, cv2.BORDER_CONSTANT, value=0)
        elif padding < 0:
            utility.print_error("WARNING: ImplantInterface::get_implant_roi: invalid padding value, setting no padding")
            padding = 0

        roi_tl_x = int((cols - self.square_crop_size)/2 + self.patient_offset_x + padding)
        roi_tl_y = int((rows - self.square_crop_size)/2 + self.patient_offset_y + padding)
        roi_br_x = int(roi_tl_x + self.square_crop_size)
        roi_br_y = int(roi_tl_y + self.square_crop_size)
        roi_square = input_frame[roi_tl_y:roi_br_y, roi_tl_x:roi_br_x]

        rotated_roi = utility.cv2_rotate(roi_square, -self.patient_rotation)
        # this converts the image to floating point format [0,1]
        #rotated_roi = skimage.transform.rotate(roi_square, -self.fov_rotation)

        crop_tl_x = (self.square_crop_size - self.implant_roi_w) / 2
        crop_tl_y = (self.square_crop_size - self.implant_roi_h) / 2
        crop_br_x = crop_tl_x + self.implant_roi_w
        crop_br_y = crop_tl_y + self.implant_roi_h

        implant_roi = rotated_roi[crop_tl_y:crop_br_y, crop_tl_x:crop_br_x]
        return implant_roi

    # # returns a rectangle defining the FOV window in pixel coordinates
    # #  frame_size       (num_rows, num_cols)
    # #  border_shrink    shrinks the fov by the specified number of pixels [units: implant pixels]
    # #                   Note: a negative value will grow the FOV border
    # def get_implant_roi_rect(self, frame_size, border_shrink=0.):
    #     rows, cols = frame_size

    #     if cols != self.image_w or rows != self.image_h:
    #         utility.print_error("WARNING: ImplantInterface::get_implant_roi_rect() - size of input frame ({}x{}) doesn't match configured input image size ({}x{})".format(
    #             cols, rows, self.image_w, self.image_h))

    #     # fov rotation
    #     T = skimage.transform.SimilarityTransform(rotation=self.patient_rotation*math.pi/180.)
    #     rot = T.params[0:2, 0:2]

    #     R = utility.Rectangle()
    #     R.ctr[0] = cols/2. + self.patient_offset_x
    #     R.ctr[1] = rows/2. + self.patient_offset_y
    #     R.axis[0] = np.dot(rot, [1., 0.])
    #     R.axis[1] = np.dot(rot, [0., 1.])
    #     # scale the high-res fov extent by the same ratio that the 10x6 fov was scaled
    #     R.extent[0] = (self.implant_roi_w / 2.) * (10. - 2. * border_shrink) / 10.
    #     R.extent[1] = (self.implant_roi_h / 2.) * (6. - 2. * border_shrink) / 6.
    #     return R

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

    def scale_ellipse_for_implant_roi(self, E):
        """assumes the ellipse axis are set to [x-axis, y-axis]"""
        if self.use_fixed_size_obj:
            E.extent[0] = self.obj_fixed_size_image_units_x / 2.
            E.extent[1] = self.obj_fixed_size_image_units_y / 2.
        elif self.dynamic_sizing_recorrect:
            E = self.dynamic_resize_ellipse_to_implant_roi(E)
        # else no change to ellipse
        return E

    def dynamic_resize_ellipse_to_implant_roi(self, E):
        """assumes the ellipse axis are set to [x-axis, y-axis]"""
        ratio_w = np.maximum(float(E.extent[0]*2.) / float(self.implant_roi_w), np.finfo(np.float32).eps)
        ratio_h = np.maximum(float(E.extent[1]*2.) / float(self.implant_roi_h), np.finfo(np.float32).eps)
        mult_w =  -log10(self.dynamic_a * ratio_w) + self.dynamic_b
        mult_h =  -log10(self.dynamic_a * ratio_h) + self.dynamic_b
        E.extent[0] *= mult_w
        E.extent[1] *= mult_h
        return E
