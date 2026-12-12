from drive import drive
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool:
    list(pool.map(drive,[(n,19700,k)for k in ['left','right','quick','brake','reverse','brief']for n in ['flow_wide_loom','wide_loom']]))
