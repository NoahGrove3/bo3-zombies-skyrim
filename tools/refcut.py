import cv2, numpy as np, sys
def cut(im, bg_thresh=38, sm_std=9.0, sm_sat=0.16, open_k=9, fill_holes=1500):
    im = im.astype(np.float32)
    bg = np.median(np.concatenate([im[:20].reshape(-1,3), im[-20:].reshape(-1,3)]), 0)
    d = np.linalg.norm(im - bg, axis=2)
    lum = im.mean(2); mx = im.max(2); mn = im.min(2)
    sat = (mx - mn) / np.maximum(mx, 1)
    g = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    mu = cv2.GaussianBlur(g, (0,0), 2.0); sd = np.sqrt(np.maximum(cv2.GaussianBlur(g*g,(0,0),2.0) - mu*mu, 0))
    m = (cv2.GaussianBlur(d,(0,0),1.0) > bg_thresh)
    smoke = (sat < sm_sat) & (sd < sm_std) & (lum < 110)
    m = (m & ~smoke).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(open_k,open_k)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:,4].argmax()).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1-m)
    for i in range(1,n2):
        if st2[i,4] < fill_holes and st2[i,0]>0 and st2[i,1]>0: m[lab2==i]=1
    return m
if __name__ == '__main__':
    for name, p in [('necro','references/necroscythe/necro_eleven.png'),('blade','references/bonegreatblade/greatblade_eleven.png')]:
        im = cv2.imread(p); m = cut(im)
        ov = im.astype(np.float32); ov[m==0] = ov[m==0]*0.25 + [0,0,90]
        cv2.imwrite(f'/tmp/claude-0/-home-claude/0ec68033-d637-57d9-8f95-48d7c09e98c8/scratchpad/mask_{name}.png', ov.astype(np.uint8))

def cut2(im, k=31, **kw):
    """the smoke trimmed off the outside only: the full outline (A), the smoke-free one (B) closed with a wide brush, their overlap"""
    im32 = im.astype(np.float32)
    bg = np.median(np.concatenate([im32[:20].reshape(-1,3), im32[-20:].reshape(-1,3)]), 0)
    A = (cv2.GaussianBlur(np.linalg.norm(im32 - bg, axis=2),(0,0),1.0) > 38).astype(np.uint8)
    B = cut(im, **kw)
    Bc = cv2.morphologyEx(B, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k)))
    m = (A & Bc).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:,4].argmax()).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1-m)
    for i in range(1,n2):
        if st2[i,4] < 4000 and st2[i,0]>0 and st2[i,1]>0: m[lab2==i]=1
    return m
