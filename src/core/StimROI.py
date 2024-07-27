import numpy as np
import cv2
import math
import rospy

from sensor_msgs.msg import CameraInfo
from core.AppCfg import AppCfg
from core import utility

import matplotlib.pyplot as plt

################################################################################
# Routines for working with the region of interest
# that is mapped to the Argus implant from the camera input images
################################################################################

class StimROI:
    '''
    StimROI Info:

    Argus System
      A2E14 Camera Input Resolution: 640x480 (NTSC)

    Argus II System

      A2E16 Camera Input Resolution: 640x480
      Patient Offset:  units of input image pixels

      Camera FOV:
        66.4 deg horizontal
        49.4 deg vertical

      Implant FOV:
        18 deg horizontal  (more precisely 17.9)
        11 deg vertical    (more precisely 10.8)

      Implant Image Size: 10x6
    '''

    # Initializer
    def __init__(self):

        self.set_cfg()


    def set_cfg(self):
        """
        Load configuration from ROS parameters and compute
        derived configuration values
        """

        # get configurations from ROS parameters
        app_cfg = AppCfg()
        userinfo = app_cfg.get_user_cfg()
        self.caminfo = app_cfg.get_cam_cfg()

        # initialize stimulation image parameters
        self.stim_width = userinfo['vision']['width']
        self.stim_height = userinfo['vision']['height']
        self.stim_fov_w_deg = userinfo['vision']['fov_width']
        self.stim_fov_h_deg = userinfo['vision']['fov_height']
        self.stim_rotation_deg = userinfo['vision']['rotation']
        # initialize patient-specific Argus parameters
        #  x/y offset:  (pixels)  offset of FOV from the center of an Argus camera frame
        #                         (offset applied AFTER rotation)
        #                         
        #                   Note: The Argus II system works by physically rotating the camera
        #                         by the specified rotation and then applying the offset
        #                         parameters in the image frame. This corresponds to the standard
        #                         transformation order of "rotate first, translate second"
        #
        #  rotation:    (degrees) rotation of FOV, applied at the image center
        #                         positive rotation: counter-clockwise rotation of image / 
        #                                            clockwise rotation of camera
        #
        self.argus_offset_x = userinfo['vision']['argus_offset_x']
        self.argus_offset_y = userinfo['vision']['argus_offset_y']

        # general Argus camera parameters
        # use the camera matrix to convert implant settings for our camera
        self.argus_cam_img_width = 640       # pixels
        self.argus_cam_img_height = 480
        self.argus_cam_fov_w = 66.4  # degrees
        self.argus_cam_fov_h = 49.4

        self.precompute_stim_image_parameters()


    def set_stimulation_parameters(self, **kwargs):
        
        state_changed = False
        
        if 'width' in kwargs and self.stim_width != kwargs['width']:
            self.stim_width = kwargs['width']
            state_changed = True
        if 'height' in kwargs and self.stim_height != kwargs['height']:
            self.stim_height = kwargs['height']
            state_changed = True
        if 'fov_width' in kwargs and self.stim_fov_w_deg != kwargs['fov_width']:
            self.stim_fov_w_deg = kwargs['fov_width']
            state_changed = True
        if 'fov_height' in kwargs and self.stim_fov_h_deg != kwargs['fov_height']:
            self.stim_fov_h_deg = kwargs['fov_height']
            state_changed = True
        if 'rotation_deg' in kwargs and self.stim_rotation_deg != kwargs['rotation_deg']:
            self.stim_rotation_deg = kwargs['rotation_deg']
            state_changed = True
        if 'argus_offset_x' in kwargs and self.argus_offset_x != kwargs['argus_offset_x']:
            self.argus_offset_x = kwargs['argus_offset_x']
            state_changed = True
        if 'argus_offset_y' in kwargs and self.argus_offset_y != kwargs['argus_offset_y']:
            self.argus_offset_y = kwargs['argus_offset_y']
            state_changed = True

        if state_changed:
            self.precompute_stim_image_parameters()

        return state_changed


    def precompute_stim_image_parameters(self):

        #
        # NOTE: variable naming:
        #       - "stim" refers to the stimulation image at the final stimulation resolution
        #       - "roi" refers to the region of interest for the stimulation image but still 
        #         using the native ressolution of the input image
        #

        # compute angular FOV
        # https://www.princetoninstruments.com/learn/camera-fundamentals/field-of-view-and-angular-field-of-view#:~:text=Field%20of%20view%20(FOV)%20is,the%20size%20of%20the%20sensor.
        #
        #   AFOV = 2*arctan((h/2)/f) = 2*arctan(h/(2f))
        #
        fx = self.caminfo.P[0]
        fy = self.caminfo.P[5]
        self.cam_fov_w_rad = 2. * np.arctan2(self.caminfo.width, 2.*fx)
        self.cam_fov_h_rad = 2. * np.arctan2(self.caminfo.height, 2.*fy)
        self.cam_fox_w_deg = np.rad2deg(self.cam_fov_w_rad)
        self.cam_fox_h_deg = np.rad2deg(self.cam_fov_h_rad)
        
        # roi rotation
        #
        # the roi rotation describes the rotation in degrees of the stimulation window
        # relative to horizontal with positive values producing a clockwise rotation
        # of the image frame relative to the image coordinates (which appears as a
        # counter-clockwise rotation in the image due to the y-axis being inverted
        # in the image)
        #
        # NOTE: the image component within the rotated window rotates opposite the direction of
        #       the window (i.e., rather than rotating the window envision keeping the window 
        #       axis-aligned and watching the image move into position behind the window)
        # 
        self.roi_rotation_rad = self.stim_rotation_deg * math.pi/180.0
        rot_ctr = (self.caminfo.width/2, self.caminfo.height/2)  
        self.image_rotMat = cv2.getRotationMatrix2D(rot_ctr, self.stim_rotation_deg, 1)

        # compute roi size and offset for our camera
        use_linear_approx = False
        if use_linear_approx:
            #
            # NOTE: the angular FOV spanned by each pixel is not uniform;
            #       therefore, this approach is an approximation that incurs some error
            #       (AFOV per pixel is greatest at the optical center and 
            #       decreases toward the image border)
            #
            image_pix_per_deg_x = self.caminfo.width / self.cam_fox_w_deg
            image_pix_per_deg_y = self.caminfo.height / self.cam_fox_h_deg
            # roi size
            self.roi_w = int(self.stim_fov_w_deg * image_pix_per_deg_x)
            self.roi_h = int(self.stim_fov_h_deg * image_pix_per_deg_y)
            # roi offset
            argus_offset_deg_x = (self.argus_cam_fov_w / self.argus_cam_img_width) * self.argus_offset_x
            argus_offset_deg_y = (self.argus_cam_fov_h / self.argus_cam_img_height) * self.argus_offset_y
            self.roi_offset_x = int(argus_offset_deg_x * image_pix_per_deg_x)
            self.roi_offset_y = int(argus_offset_deg_y * image_pix_per_deg_y)
        else:
            #
            # NOTE: this method uses trigonomtric operators for an exact result
            #

            # roi size
            self.roi_w = 2.*fx*np.tan(np.deg2rad(self.stim_fov_w_deg)/2.)
            self.roi_h = 2.*fy*np.tan(np.deg2rad(self.stim_fov_h_deg)/2.)

            # Argus camera
            # compute Argus focal length
            argus_fx = self.argus_cam_img_width / (2. * np.tan(np.deg2rad(self.argus_cam_fov_w)/2.))
            argus_fy = self.argus_cam_img_height / (2. * np.tan(np.deg2rad(self.argus_cam_fov_h)/2.))
            # convert Argus offset from units of pixels to radians
            #
            #  NOTE: do not divide the offset angle by 2 here, since this angle
            #        is a measurement from the optical center rather than a full-
            #        image-width measurement; similarly, do not multiply the result
            #        by 2 since we are not converting from half- to full-image-width
            #
            argus_offset_rad_x = np.arctan2(self.argus_offset_x, argus_fx)
            argus_offset_rad_y = np.arctan2(self.argus_offset_y, argus_fy)

            # roi offset
            # convert offset from radians to the equivalent pixel offset for our camera
            self.roi_offset_x = int(fx * np.tan(argus_offset_rad_x))
            self.roi_offset_y = int(fy * np.tan(argus_offset_rad_y))
            
        # square crop parameters
        # compute a square crop size that fully contains the roi following any rotation angle
        self.square_crop_size = int(math.ceil(math.sqrt(self.roi_w ** 2 + self.roi_h ** 2)))
        self.square_crop_size += self.square_crop_size % 2  # round up to an even number
        
        # roi offset limits
        # compute min / max offsets to keep the ROI fully within the input image for any rotation angle
        min_side = min(self.caminfo.height, self.caminfo.width)
        self.roi_max_offset = int(math.floor((min_side - self.square_crop_size) / 2))
        # apply offset limits to roi parameters
        self.roi_offset_x = max(min(self.roi_offset_x, self.roi_max_offset), -self.roi_max_offset)
        self.roi_offset_y = max(min(self.roi_offset_y, self.roi_max_offset), -self.roi_max_offset)         

        # compute the roi center point w/in the input image
        image_ctr = np.array([self.caminfo.width/2, self.caminfo.height/2])
        # The roi offset is specified as the offset after rotation (post-rotation offset).
        # Here we want to find the origin of the roi within the prerotated image (pre-rotation offset).
        # Here we are also computing the position of the image window rather than the image
        # content, so it would seem we need the negated rotation direction here but that actually doesn't work
        R = utility.getRot2D(self.roi_rotation_rad)
        roi_offset = np.array([self.roi_offset_x, self.roi_offset_y])
        roi_offset_preRot = np.dot(R, roi_offset)
        # apply the roi offset from center in the input image
        image_roi_ctr = image_ctr + roi_offset_preRot
        self.image_roi_ctr_x = image_roi_ctr[0]
        self.image_roi_ctr_y = image_roi_ctr[1]        

        # square crop parameters (cont)
        self.square_crop_tl_x = int(self.image_roi_ctr_x - self.square_crop_size/2)
        self.square_crop_tl_y = int(self.image_roi_ctr_y - self.square_crop_size/2)
        self.square_crop_br_x = int(self.square_crop_tl_x + self.square_crop_size)
        self.square_crop_br_y = int(self.square_crop_tl_y + self.square_crop_size)
        # roi within square crop (post-rotation)
        self.rotated_square_crop_roi_tl_x = int((self.square_crop_size - self.roi_w) / 2)
        self.rotated_square_crop_roi_tl_y = int((self.square_crop_size - self.roi_h) / 2)
        self.rotated_square_crop_roi_br_x = int(self.rotated_square_crop_roi_tl_x + self.roi_w)
        self.rotated_square_crop_roi_br_y = int(self.rotated_square_crop_roi_tl_y + self.roi_h)

        # roi within input image
        # (not axis-aligned if roi rotation is non-zero, therefore use a Rectangle instance)
        self.image_roi_rect = self.get_roi_rectangle()
        self.image_roi_vertices = self.image_roi_rect.vertices()

        # roi within rotated input image
        # (always axis-aligned, therefore just compute tl / br corners)
        self.rotated_image_roi_tl_x = int((self.caminfo.width - self.roi_w) / 2) + self.roi_offset_x
        self.rotated_image_roi_tl_y = int((self.caminfo.height - self.roi_h) / 2) + self.roi_offset_y
        self.rotated_image_roi_br_x = int(self.rotated_image_roi_tl_x + self.roi_w - 1)
        self.rotated_image_roi_br_y = int(self.rotated_image_roi_tl_y + self.roi_h - 1)

        # # padding
        # self.padding = self.square_crop_size / 2 - (self.caminfo.width / 2 - self.max_offset_x)
        # # center
        # self.self.argus_offset_x = self.patient_fov_offset_x * (self.caminfo.width / self.cam_fox_w_deg)
        # self.self.argus_offset_y = self.patient_fov_offset_y * (self.caminfo.height / self.cam_fox_h_deg)
        # self.u_center = int(self.caminfo.width/2 + self.self.argus_offset_x + self.padding)
        # self.v_center = int(self.caminfo.height/2 + self.self.argus_offset_y + self.padding)


    # Return region of interest bounds for initial square crop containing the
    # rectangular roi; this square roi is used to pre-crop the image before
    # applying the roi rotation in order to reduce computational load of applying the rotation
    # (since image rotation is computationally expensive)
    def get_square_crop_bounds(self):
        return [self.square_crop_tl_x, self.square_crop_tl_y, self.square_crop_br_x, self.square_crop_br_y]
    

    def get_rotated_square_crop_roi_bounds(self):
        return [self.rotated_square_crop_roi_tl_y, self.rotated_square_crop_roi_br_y, 
                self.rotated_square_crop_roi_tl_x, self.rotated_square_crop_roi_br_x]


    def in_img(self, u, v):
        """
        Check if pixel is inside image
        """

        # if outside image
        if (u < 0 or u > self.caminfo.width or
            v < 0 or v > self.caminfo.height):
            return False
        # if inside image
        else:
            return True


    def in_roi(self, u, v):
        """
        Check if a pixel location in the input image falls within the roi for the implant
        """

        # first compute the rotated pixel location
        pixel = np.array([u, v, 1])
        pixel = np.dot(self.rotMat, pixel)

        # compare rotated pixel location to the rotated image roi
        # If outside crop region
        if (pixel[0] < self.rotated_image_roi_tl_x or pixel[0] > self.rotated_image_roi_br_x or
            pixel[1] < self.rotated_image_roi_tl_y or pixel[1] > self.rotated_image_roi_br_y):
            return False
        # If inside crop region
        else:
            return True


    def closest_on_line_seg(self, P, A, B):
        """
        Find closest point on line segement [A,B] to point P
        """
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
        """
        Find closest point on rectangle to point P where 4 corners of rectangle
        is defined by (x,y) coordinates TL, TR, BR, BL
        """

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


    def closest_on_roi_rect(self, P):

        # transform point to rotated image space
        P = np.array([P[0], P[1], 1])
        P = np.dot(self.rotMat, P)
        P = P[:2]

        # form bounding rectangle for the roi
        TL = np.array([self.rotated_image_roi_tl_x, self.rotated_image_roi_tl_y])
        TR = np.array([self.rotated_image_roi_br_x, self.rotated_image_roi_tl_y])
        BR = np.array([self.rotated_image_roi_br_x, self.rotated_image_roi_br_y])
        BL = np.array([self.rotated_image_roi_tl_x, self.rotated_image_roi_br_y])

        # find closest point on bounding rectangle
        point = self.closest_on_rect(P, TL, TR, BR, BL)

        # convert point from rotated image to implant coordinates
        final_point = [0, 0]
        final_point[1] = int((point[0] - self.rotated_image_roi_tl_x)/(self.rotated_image_roi_br_x - self.rotated_image_roi_tl_x) * (self.stim_width-1))
        final_point[0] = int((point[1] - self.rotated_image_roi_tl_y)/(self.rotated_image_roi_br_y - self.rotated_image_roi_tl_y) * (self.stim_height-1))
        return final_point


    def crop_to_roi(self, img, interp=cv2.INTER_LINEAR):
        """
        Crop the input image to the roi defined by the implant parameters and
        return the full-res roi (do not down-size to the implant resultion)

        Params:
            img     full-res image to be cropped to ROI (may be RGB, depth, etc.)
            interp  interpolation method to use for rotating image (any cv2 supported method)
                      Default: cv2.INTER_LINEAR
        Return:
            full-res cropped ROI region 
        """

        #  1. extract square ROI larger than the implant ROI
        #     (for more effecient computation compared to rotating the entire image)
        #  2. rotate square ROI
        #  3. extract rectangular implant ROI from rotated square ROI

        # Verify image size
        rows, cols = img.shape[0:2]
        if cols != self.caminfo.width or rows != self.caminfo.height:
            rospy.logwarn("StimROI::crop_to_roi() - size of input image ({}x{}) doesn't match preconfigured input image size ({}x{})".format(
                cols, rows, self.caminfo.width, self.caminfo.height))

        # # if max offset allows FOV to leave the image boundary, then add black border padding
        # # to the input image equal to the amount of potential FOV overhang
        # #  NOTE: if min/max offset is defined to keep the entire implant ROI within the input image,
        # #        then padding should compute to zero
        # if self.padding > 0:
        #     img = cv2.copyMakeBorder(img, self.padding, self.padding, self.padding, self.padding, cv2.BORDER_CONSTANT, value=0)
        # elif self.padding < 0:
        #     rospy.logwarn("StimROI::crop_to_roi: invalid padding value, setting no padding")
        #     padding = 0

        # extract square crop of input image centered on roi
        square_crop = img[self.square_crop_tl_y:self.square_crop_br_y, 
                          self.square_crop_tl_x:self.square_crop_br_x]

        # rotate square crop
        rotated_square_crop = utility.rotateImage_angle(square_crop, self.roi_rotation_rad, interp=interp)

        # extract final roi from rotated square crop
        image_roi = rotated_square_crop[self.rotated_square_crop_roi_tl_y:self.rotated_square_crop_roi_br_y, 
                                        self.rotated_square_crop_roi_tl_x:self.rotated_square_crop_roi_br_x]

        # cv2.imshow("square_crop", square_crop)
        # cv2.imshow("rotated_square_crop", rotated_square_crop)
        # cv2.imshow("image_roi", image_roi)
        # cv2.waitKey(0)
        #rospy.sleep(0.1)

        # print(f'rotation angle: {self.roi_rotation_rad}')

        # fig = plt.figure()
        # rows = 2
        # columns = 2
        # # Adds a subplot at the 1st position
        # fig.add_subplot(rows, columns, 1)
        # plt.imshow(img)
        # plt.axis('off')
        # plt.title("img")
        # # Adds a subplot at the 2nd position
        # fig.add_subplot(rows, columns, 2)
        # plt.imshow(square_crop)
        # plt.axis('off')
        # plt.title("square_crop")
        # # Adds a subplot at the 3rd position
        # fig.add_subplot(rows, columns, 3)
        # plt.imshow(rotated_square_crop)
        # plt.axis('off')
        # plt.title("rotated_square_crop")
        # # Adds a subplot at the 4th position
        # fig.add_subplot(rows, columns, 4)
        # plt.imshow(image_roi)
        # plt.axis('off')
        # plt.title("image_roi")
        # plt.show()


        # # Downsample to implant resolution
        # implant_roi = cv2.resize(implant_roi, (self.stim_width, self.stim_height), interpolation=cv2.INTER_AREA)

        return image_roi


    def get_stim_img_coordinate(self, img_uv):
        """
        Converts an input image pixel location to implant coordinates relative to the implant ROI

        Parameters
            img_uv  (pixels) (x,y) pixel location in input image coordinates
        Returns
            tuple:
                implant_uv  (pixels) (x,y) pixel location in implant coordinates
                is_in_roi   (boolean) whether the implant pixel location (implant_uv)
                            lies within bounds of the implant roi
        """

        # transform image pixel to rotated image space
        pixel = np.array([img_uv[0], img_uv[1], 1])
        rotated_pixel = np.dot(self.rotMat, pixel)
        
        # compute pixel location in implant coordinates        
        implant_u = int((rotated_pixel[0] - self.rotated_image_roi_tl_x) / self.roi_w * self.stim_width)
        implant_v = int((rotated_pixel[1] - self.rotated_image_roi_tl_y) / self.roi_h * self.stim_height)

        if (implant_u >= 0 and implant_u < self.stim_width and implant_v >= 0 and implant_v < self.stim_height):
            return (implant_u, implant_v), True
        else:
            return (implant_u, implant_v), False


    def get_roi_rectangle(self, border_shrink=0):
        """
        Returns the coordinates for the implant ROI/FOV within the input image

        Parameters:
            frame_size       (num_rows, num_cols)
            border_shrink    shrinks the fov by the specified number of pixels [units: implant pixels]
                            Note: a negative value will grow the FOV border
        Returns:
            utility.Rectangle    rectangle outlining the implant ROI within the input image
        """

        # fov rotation
        # the roi rotation specifies what direction the image is being rotated,
        # which goes in the opposite direction from the image frame
        # so it would seem we need the negated rotation direction here but that actually doesn't work
        rot = utility.getRot2D(self.roi_rotation_rad)
        # scikit produces a clockwise (backwards) rotation even though its documentation says otherwise!
        #T = skimage.transform.SimilarityTransform(rotation=self.stim_rotation_deg*math.pi/180.)
        #rot = T.params[0:2,0:2]

        rect = utility.Rectangle()
        rect.ctr[0] = self.image_roi_ctr_x
        rect.ctr[1] = self.image_roi_ctr_y
        rect.axis[0] = np.dot(rot, [1., 0.])
        rect.axis[1] = np.dot(rot, [0., 1.])

        if border_shrink != 0:
            # scale the high-res fov extent by the same ratio that the 10x6 fov is scaled
            rect.extent[0] = (self.roi_w / 2.) * (10. - 2. * border_shrink) / 10.
            rect.extent[1] = (self.roi_h / 2.) * (6. - 2. * border_shrink) / 6.
        else:
            rect.extent[0] = (self.roi_w / 2.)
            rect.extent[1] = (self.roi_h / 2.)

        return rect


    def draw_roi_on_image(self, img, color_RGB=(200, 0, 0), line_thickness=2):
        """
        Given an image frame (assumed to contain the full input image), 
        draw the rectangular border of the implant ROI on the image

        Note: if the provided image does not match the preconfigured input image size, then
              the ROI coordinates for the preconfigured input image size are scaled to
              match the provided image
        """

        # compute roi scale factors if input image is different than the preconfigured size
        rows, cols = img.shape[0:2]
        scale_x = 1
        scale_y = 1
        if cols != self.caminfo.width:
            scale_x = cols/self.caminfo.width
        if rows != self.caminfo.height:
            scale_y = rows/self.caminfo.height
        scale = np.array([scale_x, scale_y])

        # get the coordinates of the implant roi for the preconfigured input image size
        vertices = self.image_roi_vertices
        # scale the vertex coordinates 
        # apply element-wise multiplication by scale for each row of vertices
        vertices = vertices * scale
        vertices = vertices.astype(np.int32)

        # draw the roi rectangle on the input image
        cv2.polylines(img, [vertices], True, color_RGB, line_thickness)
        return img


    def draw_roi_grid_on_image(self, img, color_RGB=(200, 0, 0), line_thickness=1):
        """
        Given an image frame (assumed to contain the full input image), 
        draw the rectangular border of the implant ROI on the image

        Note: if the provided image does not match the preconfigured input image size, then
              the ROI coordinates for the preconfigured input image size are scaled to
              match the provided image
        """

        # compute roi scale factors if input image is different than the preconfigured size
        rows, cols = img.shape[0:2]
        scale_x = 1
        scale_y = 1
        if cols != self.caminfo.width:
            scale_x = cols/self.caminfo.width
        if rows != self.caminfo.height:
            scale_y = rows/self.caminfo.height
        scale = np.array([scale_x, scale_y])

        # get the coordinates of the implant roi for the preconfigured input image size
        vertices = self.image_roi_vertices
        # scale the vertex coordinates 
        # apply element-wise multiplication by scale for each row of vertices
        vertices = vertices * scale

        # draw the roi rectangle on the input image
        cv2.polylines(img, [vertices.astype(np.int32)], True, color_RGB, line_thickness)

        # draw the grid lines within the roi rectangle
        return img        


    def downsample_to_implant_resolution(self, img, interp=cv2.INTER_LINEAR):
        return cv2.resize(img, (self.stim_width, self.stim_height), interpolation=interp)