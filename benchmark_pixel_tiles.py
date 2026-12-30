"""Run from each comparison checkout in a fresh Linux Python process.

Synthetic four-million-pixel fixture; no browser or external media.
Peak RSS uses Linux ru_maxrss (KiB), including input image allocations.
"""
import json
import resource
import sys
import time
from PIL import Image
from pixel_probe_receipt import receipt


def main():
    if sys.platform != "linux":
        raise SystemExit("benchmark reports Linux ru_maxrss in KiB only")
    before=Image.new("RGB",(2000,2000),(10,20,30))
    after=before.copy()
    after.paste((11,20,60),(200,200,1800,1800))
    probes=[dict(id="all",box=[0,0,2000,2000],min_changed=2560000,max_changed=2560000),
            dict(id="overlap",box=[1010,240,1810,1800],min_changed=1232400,max_changed=1232400)]
    pre=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    started=time.perf_counter()
    report=receipt(before,after,dict(delta=10,probes=probes))
    elapsed=time.perf_counter()-started
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if not report["matched"] or report["whole_frame_changed_pixels"]!=2560000:
        raise RuntimeError("synthetic geometry counts disagree")
    print(json.dumps(dict(input_peak_rss_kib=pre,peak_rss_kib=peak,
                          elapsed_seconds=elapsed,report=report),sort_keys=True))


if __name__=="__main__":
    main()
