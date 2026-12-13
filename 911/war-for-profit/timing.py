"""Recheck the published WTC 7 roofline plot. Python 3.10+.
Default input is the adjacent CSV. Use --pdf ncstar1a.pdf to extract the plot
markers afresh from PDF page 88. PDF mode needs PyMuPDF (tested with 1.27).
The optional --start and --end set the approximate interval in seconds.
"""
import argparse
import csv
import hashlib
from pathlib import Path
from statistics import linear_regression

SOURCE = "https://nvlpubs.nist.gov/nistpubs/Legacy/NCSTAR/ncstar1a.pdf"
DIGEST = "03c801bc1338533b54c6a64a66f074165c9429a59df11e2f58a19f5da91aef09"
CSV = Path(__file__).with_name("roofline.csv")

def digitize(path):
    import fitz
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("PDF has changed. Check the figure and axes before reusing the calibration.")
    with fitz.open(path) as pdf:
        points = set()
        for item in pdf[87].get_drawings():
            box = item["rect"]
            if item["type"] != "fs" or item["fill"] != (0., 0., 0.):
                continue
            if not (3 < box.width < 3.3 and 3 < box.height < 3.3 and 186 < box.x0 < 460 and box.y1 < 282):
                continue
            # Figure 3-15. Horizontal axis 0 to 5.5 s. Upward axis 0 to 120 ft/s.
            # Each black marker is drawn twice at the same position. Count once.
            x = (box.x0 + box.x1) / 2
            y = (box.y0 + box.y1) / 2
            t = (x - 168.12) * 5.5 / (468.48 - 168.12)
            v = (279.36 - y) * 120 * 0.3048 / (279.36 - 83.22)
            points.add((round(t, 4), round(v, 4)))
        if len(points) != 20:
            raise ValueError("Unexpected marker count")
        return sorted(points)

def measure(series, start, end):
    # Quantize time only to decide membership near nominal endpoints.
    pairs = [(t,v) for t,v in series if start <= round(t,2) <= end]
    if len(pairs) < 3:
        raise ValueError("Select a range containing at least three markers")
    return len(pairs), linear_regression(*zip(*pairs)).slope

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--start", type=float, default=1.75)
    parser.add_argument("--end", type=float, default=4.00)
    args = parser.parse_args()
    with CSV.open(encoding="utf8", newline="") as handle:
        series = [(float(x["time_s"]),float(x["velocity_m_per_s"])) for x in csv.DictReader(handle)]
    if args.pdf and digitize(args.pdf) != series:
        raise ValueError("Plot differs from supplied observations")
    for lo,hi in dict.fromkeys([(args.start,args.end),(1.75,4.0),(1.98,4.0),(1.75,3.75),(1.5,4.25)]):
        n, slope = measure(series,lo,hi)
        print(f"{lo:.2f} to {hi:.2f} s, {n} markers, fitted acceleration {slope:.3f} m/s^2")
    print(f"73.8 m from rest under gravity alone: {(2*73.8/9.81)**0.5:.3f} s. Reported descent 5.4 s.")
    print("Marker times are relative to visible roof movement. The fit cannot identify the initiating event.")

if __name__ == "__main__":
    main()
