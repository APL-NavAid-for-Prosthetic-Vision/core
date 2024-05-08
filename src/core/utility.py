# UTILITY FUNCTIONS FOR SOME CV STUFF (FOR IMPLANTCROP)
# I DON'T KNOW IF ANYTHING HERE IS BEING USED
# I DIDN'T DELETE IT IN CASE IT's NEEDED

import copy
import math
import numpy as np
import cv2
import tf
from geometry_msgs.msg import Pose
from nav_msgs.msg import Path

from PyQt5 import QtGui


class LineSegment:

    def __init__(self):
        self.v0 = np.array([0., 0.])
        self.v1 = np.array([0., 0.])

class Rectangle:

    def __init__(self):
        self.ctr = np.array([0., 0.])
        self.axis = np.array([[1., 0.], [0., 1.]])  # rectangle axis orientations: default [x-axis, y-axis]
        self.extent = np.array([1., 1.])            # half-lengths along each axis

    # these "side" names assume default axis orientation of [x-axis, y-axis]
    def left_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr - self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def right_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr + self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def upper_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] + self.extent[1] * self.axis[1]
        return LS

    def lower_side(self):
        LS = LineSegment()
        LS.v0 = self.ctr - self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        LS.v1 = self.ctr + self.extent[0] * self.axis[0] - self.extent[1] * self.axis[1]
        return LS

    def vertices(self):
        """
        Compute and return the coordinates of the rectangle vertices

        Return:
            (4x2) int32 numpy.array   four vertex coordinates of the rectangle
        """
        v1 = self.ctr + self.axis[0] * self.extent[0] + self.axis[1] * self.extent[1]
        v2 = self.ctr + self.axis[0] * self.extent[0] - self.axis[1] * self.extent[1]
        v3 = self.ctr - self.axis[0] * self.extent[0] - self.axis[1] * self.extent[1]
        v4 = self.ctr - self.axis[0] * self.extent[0] + self.axis[1] * self.extent[1]
        vertices = np.array([v1, v2, v3, v4], dtype=np.int32)
        vertices = vertices.reshape((-1, 1, 2))
        return vertices

    def copy(self):
        return copy.deepcopy(self)


class Ellipse:
    def __init__(self):
        self.ctr = np.array([0., 0.])
        self.axis = np.array([[1., 0.], [0., 1.]])  # ellipse axis: default [x-axis, y-axis]
        self.extent = np.array([1., 1.])            # half-lengths along each axis

    def copy(self):
        return copy.deepcopy(self)

    def get_matrix(self):
        # Compute the ellipse matrix
        # D is the diagonal vector of inverse half-length ellipse extents
        d1 = self.extent[0] ** 2.
        d2 = self.extent[1] ** 2.
        eps = 0.0001
        if (d1 < eps or d2 < eps):
            print("WARNING: ellipse with zero extent")
            print("  extent: {}".format(self.extent))
            print("  d1: {}, d2: {}".format(d1,d2))
            return None
        else:
            D2 = np.array([[1./d1, 0.], [0., 1./d2]])
            # V is 2x2 matrix whose columns are the rectangle axis
            V = np.array([[self.axis[0][0], self.axis[1][0]], [self.axis[0][1], self.axis[1][1]]])
            #return V * D2 * np.transpose(V)
            return np.matmul(np.matmul(V,D2), np.transpose(V))


def project_point_to_rect(pt, rect):
    """
    Returns the projected position of a 2D point onto a 2D rectangle.
    If the point lies within the rectangle, then the position of the point is returned.
    If the point lies outside the rectangle, then the point on the rectangle boundary
    closest to the point outside the rectangle is returned.
    :param pt: 1x2 numpy array
    :param rect: utility.Rectangle object
    :return: 1x2 numpy array
    """

    # check if point lies within the rectangle
    if rect_contains_point_offset(rect, pt - rect.ctr):
        # point lies within rectangle
        return pt

    else:

        # Rotate space such that rectangle is axis-aligned with axis0 = [1,0] and axis1 = [0,1].
        R = np.array([rect.axis[0], rect.axis[1]])
        # Also, to simplify determination of the boundary location closest to the point
        # apply a skew factor to the Euclidean space, transforming the rectangle
        # into a square
        x_skew = rect.extent[1] / rect.extent[0]

        rect2 = Rectangle()
        rect2.ctr = np.matmul(R, rect.ctr)
        rect2.ctr[0] *= x_skew
        rect2.extent = rect.extent
        rect2.extent[0] *= x_skew
        pt2 = np.matmul(R, pt)
        pt2[0] *= x_skew

        # to simplify determination of the boundary location closest to the point
        # apply a skew factor to the Euclidean space, transforming the rectangle
        # into a square
        #x_skew = rect.extent[1] / rect.extent[0]
        #rect_skew = rect.copy()
        #rect_skew.ctr[0] *= x_skew
        #rect_skew.extent[0] *= x_skew
        #pt_skew = copy.deepcopy(pt)
        #pt_skew[0] *= x_skew

        # compute the point of intersection between the rectangle boundary and
        # the line segment connecting the rectangle center point to the point
        # outside the rectangle
        ctr_offset = pt2 - rect2.ctr
        angle = compute_angle(ctr_offset)
        if angle >= -45. and angle < 45.:
            rect_edge = rect2.right_side()
        elif angle >= 45. and angle < 135.:
            rect_edge = rect2.upper_side()
        elif (angle >= 135. and angle <= 180.) \
                or (angle >= -180. and angle < -135.):
            rect_edge = rect2.left_side()
        elif angle >= -135. and angle < -45.:
            rect_edge = rect2.lower_side()
        else:
            print("ERROR: no rect edge selected")
            print("Terminating Program")
            assert False
        LS = LineSegment()
        LS.v0 = rect2.ctr
        LS.v1 = rect2.ctr + ctr_offset
        intersection = line_segment_intersection(LS, rect_edge)
        if intersection is None:
            print("ERROR: expected point of intersection not found")
            print("Terminating Program")
            assert False
        else:
            # compute the unrotated, un-skewed point of projection
            proj_pt = np.array([intersection[0] / x_skew, intersection[1]])
            return np.matmul(np.transpose(R), proj_pt)


def compute_angle(v):
    return math.degrees(math.atan2(v[1], v[0]))


def fit_ellipse_to_bbox(bbox):
    """bbox format:  [xmin, ymin, xmax, ymax]
       returns ellipse with the default axis format [x-axis, y-axis]"""
    E = Ellipse()
    E.ctr[0] = (bbox[0] + bbox[2]) / 2.
    E.ctr[1] = (bbox[1] + bbox[3]) / 2.
    bbox_w, bbox_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    E.extent[0] = bbox_w / 2.
    E.extent[1] = bbox_h / 2.
    return E

# Uses method: https://www.geometrictools.com/Documentation/IntersectionRectangleEllipse.pdf
#
# inputs:
#   Note: all values below are 1D arrays with 2 elements representing 2D points;
#         the array[2] values belows are arrays holding two 1D array values
#
#   E.ctr           ellipse center (2 element array)
#   E.axis[2]       major / minor axis (2D array)
#   E.extent[2]     half-lengths along major / minor axis
#   R.ctr           rectangle centerpoint (2 element array)
#   R.axis[2]       major and minor axis  (2D array)
#   R.extent[2]     half lengths along major / minor axis
def ellipse_intersects_rect(E, R):

    # Compute the ellipse matrix
    E_matrix = E.get_matrix()

    # Translate so ellipse center is at origin
    # C represents rectangle center; K is for ellipse center
    # CmK is the position of the rectangle center relative to the ellipse center
    CmK = R.ctr - E.ctr

    # check if ellipse center is in the rectangle
    if rect_contains_point_offset(R, -CmK):
        return True

    # Check if any rectangle vertex is within the ellipse
    PmK = []
    j = 0
    s1 = -1
    for i1 in range(0, 2):
        s0 = -1
        for i0 in range(0, 2):
            PmK.append(CmK + s0*R.extent[0]*R.axis[0] + s1*R.extent[1]*R.axis[1])
            if ellipse_contains_point_offset(E_matrix, PmK[j]):
                return True
            s0 += 2
            j += 1
        s1 += 2

    # Check if any rectangle edge overlaps with ellipse
    edge = [[0,1], [1,3], [3,2], [2,0]]
    for j in range(0, 4):
        if ellipse_overlaps_edge(E_matrix, PmK[edge[j][0]], PmK[edge[j][1]]):
            return True

    return False


def ellipse_contains_point_offset(E_matrix, PmK):
    return np.dot(PmK, np.dot(E_matrix, PmK)) <= 1


def ellipse_overlaps_edge(E_matrix, P0mK, P1mK):
    D = P1mK - P0mK
    MP0mK = np.dot(E_matrix, P0mK)
    q0 = np.dot(P0mK, MP0mK) - 1.
    q1 = np.dot(D, MP0mK)
    q2 = np.dot(D, np.dot(E_matrix, D))
    discriminant = q1**2. - q0*q2
    if discriminant >= 0:
        # the line containing P0 and P1 intersects the ellipse. Determine
        # whether the segment connecting P0 and P1 intersects the ellipse.
        rootDiscr = math.sqrt(discriminant)
        t0 = (-q1 - rootDiscr) / q2
        t1 = (-q1 + rootDiscr) / q2
        return line_segments_overlap([0., 1.], [t0, t1])
    else:
        return False


def line_segments_overlap(segA, segB):
    return segA[0] < segB[1] and segA[1] > segB[0]

def line_segment_intersection(LS1, LS2):
    """This implementation follows the line-line intersection method described at
    https://www.topcoder.com/community/data-science/data-science-tutorials/geometry-concepts-line-intersection-and-its-applications/"""

    # compute line segments to line format:
    #  Ax + By = C

    y1, y2 = LS1.v0[1], LS1.v1[1]
    x1, x2 = LS1.v0[0], LS1.v1[0]
    A1 = y2 - y1
    B1 = x1 - x2
    C1 = A1*x1 + B1*y1

    y1, y2 = LS2.v0[1], LS2.v1[1]
    x1, x2 = LS2.v0[0], LS2.v1[0]
    A2 = y2 - y1
    B2 = x1 - x2
    C2 = A2*x1 + B2*y1

    # now solve for the point of intersection
    eps1 = 0.0001
    det = A1*B2 - A2*B1
    if det > -eps1 and det < eps1:
        # lines are approximately parallel
        return None
    else:
        x = (B2*C1 - B1*C2)/det
        y = (A1*C2 - A2*C1)/det

        # check that the point of intersection lies on each line segment
        eps2 = 0.01
        if min(x1,x2) - eps2 > x or x > max(x1,x2) + eps2:
            return None
        else:
            return np.array([x, y])

def rect_contains_point_offset(R, V):
    return abs(np.dot(R.axis[0], V)) <= R.extent[0] and \
           abs(np.dot(R.axis[1], V)) <= R.extent[1]


def opencv_img_to_qimage(cv_im):
    if cv_im.size == 0:
        print('WARNING: OpenCV image size is 0, returning empty image')
        return QtGui.QImage()
    else:
        # BGR
        if len(cv_im.shape) == 3:
            h, w, bytesPerPixel = cv_im.shape
            bytesPerLine = bytesPerPixel * w
            cv_im = cv2.cvtColor(cv_im, cv2.COLOR_BGR2RGB)
            qimage = QtGui.QImage(cv_im.data, w, h, bytesPerLine, QtGui.QImage.Format_RGB888)
        # Grayscale
        elif len(cv_im.shape) == 2:
            h, w = cv_im.shape
            bytesPerLine = 3 * w
            cv_im3 = np.zeros((h, w, 3), np.uint8)
            cv_im3[:, :, 0], cv_im3[:, :, 1], cv_im3[:, :, 2] = cv_im, cv_im, cv_im
            qimage = QtGui.QImage(cv_im3.data, w, h, bytesPerLine, QtGui.QImage.Format_RGB888)
        return qimage


def buildXfm3D(R, t):
    """
    Builds 3D homogeneous transform from 3x3 rotation and translation
    Params:
      R  (3x3 np.array) rotation matrix 
      t  (3x1 np.array) translation vector
    Return:
      T (4x4 np.array) homogeneous transform matrix
    """
    T = np.zeros((4,4))
    T[:3,:3] = R
    T[:3,3] = t
    T[3,3] = 1
    return T


def applyXfm3D(T, v):
    """
    Applies 3D homogeneous transform to a 3D non-homogeneous vector
    Params:
      T  (4x4 np.array) homogeneous transform where
         T[:3,:3] is the 3x3 rotation matrix
         T[:3,3] is the 3x1 translation vector
      v  (3x1 np.array) 3D input vector to be transformed
    Return:
      v2 (3x1 np.array) 3D output vector
    """
    return T[:3,:3].dot(v) + T[:3,3]


def invertXfm3D(T):
    """
    Compute the inverse of a 3D homogeneous transform
    Params:
      T  (4x4 np.array) homogeneous transform where
         T[:3,:3] is the 3x3 rotation matrix
         T[:3,3] is the 3x1 translation vector
    Return:
      inv(T) (4x4 np.array) inverse of T
    """
    Rinv = np.transpose(T[:3,:3])

    Tinv = np.zeros((4,4))
    Tinv[:3,:3] = Rinv
    Tinv[:3,3] = -Rinv.dot(T[:3,3])
    Tinv[3,3] = 1
    return Tinv


def RPY2Rot(rpy):
    """
    This function converts from {Roll, Pitch, Yaw} notation to a 3x3 rotation matrix

    NOTE: Roll, Pitch, Yaw XYZ about a fixed basis vectors for the axes (the RPY convention)
    is equivalent to the Euler ZYX convention for rotation about moving basis vectors
    while swapping the order of the rotation angles (YPR convention).

    Reference:  https://en.wikipedia.org/wiki/Euler_angles
                http://web.mit.edu/2.05/www/Handout/HO2.PDF
    """
    # precompute
    roll = rpy[0]
    pitch = rpy[1]
    yaw = rpy[2]
    cos_r, sin_r = math.cos(roll), math.sin(roll)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    # rotation matrix
    rot = np.array([
        [cos_y * cos_p, cos_y * sin_p * sin_r - sin_y * cos_r, cos_y * sin_p * cos_r + sin_y * sin_r],
        [sin_y * cos_p, sin_y * sin_p * sin_r + cos_y * cos_r, sin_y * sin_p * cos_r - cos_y * sin_r],
        [-sin_p, cos_p * sin_r, cos_p * cos_r]
    ])
    return rot


# def Quat2Rot(quat):
#     """
#     This function converts from Quaternion (x,y,z,w) notation to a 3x3 rotation matrix
#     """
#     print("ERROR: not implemented")
#     assert(False)


def getRot2D(theta):
    """
    Parameters:
        theta   (radians) angle of rotation
    Returns:
        (np.array 2x2) 2D rotation matrix
    """
    c, s = math.cos(theta), math.sin(theta)
    return np.array(((c, -s), (s, c)))


def rotateImage_angle(img, angle_rad, rot_ctr=None, interp=cv2.INTER_LINEAR):
    """
    Parameters
        img         input image to rotate
        angle_rad       (radians) angle of 2D rotation
        rot_ctr     ((x,y) pixels) center of image rotation
                      Default: center of image
        interp      interpolation method (cv2 supported interpolation)
                      Default: cv2.INTER_LINEAR
    """
    if rot_ctr is None:
        (rows, cols) = img.shape[:2]
        rot_ctr = (cols/2, rows/2)
    scale = 1
    angle_deg = angle_rad * 180 / math.pi
    rotMat = cv2.getRotationMatrix2D(rot_ctr, angle_deg, scale)
    return cv2.warpAffine(img, rotMat, (cols, rows), flags=interp)


def rotateImage_rotMat(img, rotMat):
    """
    Parameters
        img     input image to rotate
        rotMat  (np.array 2x3) a transformation matrix obtained from
                               cv2.getRotationMatrix2D() to apply to image
    """
    (rows, cols) = img.shape[:2]
    return cv2.warpAffine(img, rotMat, (cols, rows))


def dirFromQuat(R):
  x = R[0]
  y = R[1]
  z = R[2]
  w = R[3]
  V = []
  V.append(2 * (x * z - w * y))
  V.append(2 * (y * z + w * x))
  V.append(1 - 2 * (x * x + y * y))
  return V


def unit_vector_horiz_diff_deg(u, v):
    """
    Return the horizontal component of the angle between two unit vectors
    u and v where a positive difference means that v is located counter-clockwise of u.
    
    Parameters:
        u,v         unit vectors (may be 2D or 3D)
    Returns:
        return      horizontal angle [-180, +180] (degrees)
    """        
    # convert to spherical coordinates for x,y plane (azimuth) and subtract
    horiz_angle = np.degrees(np.arctan2(u[1], u[0]) - np.arctan2(v[1], v[0]))
    if horiz_angle > 180:
        horiz_angle -= 360
    elif horiz_angle < -180:
        horiz_angle += 360
    return horiz_angle


def unit_vector_vert_diff_deg(u, v):
    """
    Return the vertical component of the angle between two unit vectors
    u and v where a positive difference means that v is above u.

    Parameters:
        u,v         unit vectors (must be 3D)
    Returns:        
        return      vertical angle [-180, +180] (degrees)
    """
    # compute the polar (vertical) angle of each vector in spherical coordinates
    # and subtract
    #  Note: the polar angle increases moving downward from the north pole
    u_theta = np.arccos(u[2] / math.sqrt(u[0]*u[0] + u[1]*u[1] + u[2]*u[2]))
    v_theta = np.arccos(v[2] / math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]))
    vert_angle = np.degrees(u_theta - v_theta)
    #print("u_phi: {}, v_phi: {}, angle {}".format(u_phi, v_phi, angle))
    return vert_angle


def T_to_PoseMsg(T):
    """
    Paramters:
        T    4x4 homogeneous transformation matrix
    Returns:
        Pose message containing the transform T
    """

    # extract quaternion from matrix
    q = tf.transformations.quaternion_from_matrix(T)

    # create a Pose message
    p = Pose()
    p.position.x = T[0][3]
    p.position.y = T[1][3]
    p.position.z = T[2][3]
    p.orientation.x = q[0]
    p.orientation.y = q[1]
    p.orientation.z = q[2]
    p.orientation.w = q[3]

    return p


def project_points_to_img(pts, fx, fy, ox, oy):
    """
    Deprojects an array of 3D positions to points on image plane
    Params
        pts     (numpy array 3 x numPts) {x,y,z} point positions
        fx,fy   camera focal length
        ox,oy   camera principal point
    Return
        numpy array with {u,v,depth} in each row
    """
    u = pts[:,0]/pts[:,2] * fx + ox     # u = (X/Z)*f + Ox
    v = pts[:,1]/pts[:,2] * fy + oy     # v = (Y/Z)*f + Oy
    return np.vstack((u,v,pts[:,2])).T    # [u,v,depth]


def regionGrowing(imageIn, imageOut, img_visited, seed, target_intensity, tolerance):
    """
    region growing method recursive function

    Params
        imageIn            Input image gray scale
        imageOut           Input image gray scale
        img_visited        matrix of size of the image, identifying visited pixes
        seed               numpy array of 2 {x,y}
        target_intensity   
        tolerance
    """
    x = seed[0]
    y = seed[1]

    # update pixel visited table
    img_visited[y,x] = 1

    # TODO implement!!

    
def regionGrowningCorrection(image, seeds, tolerance):
    """
    Region Growning method for correcting the intensity of the visual feedback
    Params
        image
        seeds        list of numpy array of 2 {x,y}
        tolerance    
    """
    # 
    imageOut = copy.deepcopy(image)
    # unvisited pixel are identify with zero, visited pixels are identify with one
    img_visited = np.zeros(image.shape, dtype=np.uint8)

    for seed in seeds:
        # check if seed was already visited
        x = seed[0]
        y = seed[1]
        if img_visited[y,x] == 0:
            intensity = image[y,x]

            # test where seeds are located
            cv2.rectangle(imageOut, (x, y), (x+1, y+1), (255,0,0), 1)

            if intensity == 0:
                # if the intensity is zero (black), it is not a centroid
                continue
            regionGrowing(image, imageOut, img_visited, seed, intensity, tolerance)
    
    return imageOut


def integrate_total_path_length_2D(path: Path):
    if len(path.poses) < 2:
        return 0
    
    total_dist = 0
    for i in range(1,len(path.poses)):
        p1 = path.poses[i-1].pose.position
        p2 = path.poses[i].pose.position
        delta = np.mat([p2.x, p2.y]) - np.mat([p1.x, p1.y])
        #delta = np.mat([p2.x, p2.y, p2.z]) - np.mat([p1.x, p1.y, p1.z])
        inc_dist = np.linalg.norm(delta)
        total_dist = total_dist + inc_dist
    
    return total_dist
