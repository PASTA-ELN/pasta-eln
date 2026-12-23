from harness import *
def main():
  import cv2, qrcode, json, numpy as np
  from PIL.ImageQt import ImageQt
  from PySide6.QtGui import QPixmap
  D=lambda im: [cv2.QRCodeDetector().detectAndDecode(cv2.resize(cv2.copyMakeBorder(im,40,40,40,40,cv2.BORDER_CONSTANT,value=(255,)*3),None,fx=f,fy=f))[0][:30] for f in (1,2,3)]+[cv2.QRCodeDetectorAruco().detectAndDecode(cv2.resize(im,None,fx=2,fy=2))[0][:30]]
  a=cv2.imread(str(AUDIT/'shots/config_qr.png')); print('app pixmap', a.shape, D(a))
  for text in (json.dumps({'url':'https://e.org/api/v2/','key':'K','config':{'title':'T','id':1,'canRead':'','canWrite':''}}), json.dumps({'url':'https://elab.example.org/api/v2/','key':'12-'+'0a1b2c3d4e'*8+'abcde','config':{'title':'Block of the group','id':123,'canRead':'{"base":30,"teams":[]}','canWrite':'{"base":20,"teams":[]}'}})):
    q=qrcode.make(text, error_correction=qrcode.constants.ERROR_CORRECT_M).get_image(); q.convert('RGB').save(TMP/'o.png'); o=cv2.imread(str(TMP/'o.png')); print('original', o.shape, D(o))
    QPixmap.fromImage(ImageQt(q)).save(str(TMP/'n.png')); n=cv2.imread(str(TMP/'n.png')); print('Qt unscaled identical', n.shape, (n==o).all(), D(n))
    QPixmap.fromImage(ImageQt(q).scaledToWidth(350)).save(str(TMP/'s.png')); s=cv2.imread(str(TMP/'s.png')); print('app scaling', s.shape, D(s), 'cv scaled', D(cv2.resize(o,(350,350),interpolation=cv2.INTER_NEAREST)), 'area', D(cv2.resize(o,(350,350),interpolation=cv2.INTER_AREA)))
  finish()
if __name__=='__main__': main()
