import numpy as np

SUPPORT = ((0.0,.72),(.28,1.0))


def pdf(x,left,mode,right):
    inside=(x>left)&(x<right)
    y=np.where(x<=mode,2*(x-left)/((right-left)*(mode-left)),
               2*(right-x)/((right-left)*(right-mode)))
    return np.where(inside,y,0)


def responsibilities(readings,modes,weights):
    columns=[pdf(readings,a,mode,b)*weight for (a,b),mode,weight in zip(SUPPORT,modes,weights,strict=True)]
    bins=np.column_stack(columns)
    total=bins.sum(axis=1)
    total=np.maximum(total,1e-15)
    return bins/total[:,None],float(np.log(total).sum())


def fit(observations):
    depths=np.asarray(observations,dtype=float)
    modes,weights=np.array([.22,.77]),np.array([.5,.5])
    alternatives=[]
    for a,b in SUPPORT:
        allowed=depths[(a+.03<=depths)&(depths<=b-.03)]
        alternatives.append(np.unique(np.r_[a+.03,allowed,b-.03]))
    previous=-float("inf")
    for _ in range(150):
        probability,likelihood=responsibilities(depths,modes,weights)
        if abs(likelihood-previous)<1e-8:
            break
        previous=likelihood
        weights=np.maximum(probability.mean(axis=0),1e-6)
        weights/=weights.sum()
        for i, ((a,b),choices) in enumerate(zip(SUPPORT,alternatives,strict=True)):
            score=[float(probability[:,i]@np.log(np.maximum(pdf(depths,a,c,b),1e-15))) for c in choices]
            modes[i]=choices[np.argmax(score)]
    _,likelihood=responsibilities(depths,modes,weights)
    return modes,weights,likelihood
