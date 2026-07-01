import streamlit as st
import openvisuspy as ovp
import matplotlib.pyplot as plt
import os
import numpy as np
import xarray as xr

# ----------------------------------
# Cache
# ----------------------------------
os.environ["VISUS_CACHE"] = "./cache"

st.set_page_config(
    page_title="Ocean Visualizer UI",
    page_icon="🌊",
    layout="wide"
)

st.title("🌊 Ocean temperature, salinity and vertical wave Visualizer UI")

# ----------------------------------
# Load lat/lon
# ----------------------------------
@st.cache_resource
def load_latlon():
    try:
        ds = xr.open_dataset("llc4320_latlon.nc")
        return ds["latitude"].values, ds["longitude"].values
    except:
        return None, None

lat_center, lon_center = load_latlon()

# ----------------------------------
# Dataset URLs
# ----------------------------------
DATASETS = {
    "Temperature (theta)": "pelican://osg-htc.org/nasa/nsdf/climate1/llc4320/idx/theta/theta_llc4320_x_y_depth.idx",
    "Salinity (salt)": "pelican://osg-htc.org/nasa/nsdf/climate1/llc4320/idx/salt/salt_llc4320_x_y_depth.idx",
    "Vertical Velocity (w)": "pelican://osg-htc.org/nasa/nsdf/climate2/llc4320/idx/w/w_llc4320_x_y_depth.idx"
}

# ----------------------------------
# Regions: dividing the lats and lons into regions
# ----------------------------------
REGIONS = {
    "Asia": {"lat": [0, 35], "lon": [60, 120]},
    "Indian Ocean": {"lat": [-40, 30], "lon": [20, 120]},
    "Atlantic": {"lat": [-50, 50], "lon": [-80, 20]},
    "Pacific": {"lat": [-60, 60], "lon": [120, 280]},
}

# ----------------------------------
# Load dataset
# ----------------------------------
@st.cache_resource
def load_dataset(url):
    return ovp.LoadDataset(url)

# ----------------------------------
# Extract function (IMPORTANT)
# ----------------------------------
def extract_region(field, lat_center, lon_center, lat_range, lon_range, time=0, depth=0, quality=-8):

    db = ovp.LoadDataset(field)

    mask = (
        (lat_center >= lat_range[0]) & (lat_center <= lat_range[1]) &
        (lon_center >= lon_range[0]) & (lon_center <= lon_range[1])
    )

    y_idx, x_idx = np.where(mask)

    if len(x_idx) == 0:
        raise ValueError("Empty region selected")

    x_min, x_max = int(x_idx.min()), int(x_idx.max()) + 1
    y_min, y_max = int(y_idx.min()), int(y_idx.max()) + 1

    data = db.db.read(
        time=time,
        x=[x_min, x_max],
        y=[y_min, y_max],
        z=[depth, depth + 1],
        quality=quality
    )[0]

    lat = lat_center[y_min:y_max, x_min:x_max]
    lon = lon_center[y_min:y_max, x_min:x_max]

    return data, lat, lon

# ----------------------------------
# UI
# ----------------------------------
selected = st.selectbox("🌊 Variable", list(DATASETS.keys()))
region_name = st.selectbox("🌍 Region", list(REGIONS.keys()))

lat_range = REGIONS[region_name]["lat"]
lon_range = REGIONS[region_name]["lon"]

st.write(f"Region: {region_name}")

# ----------------------------------
# Load dataset
# ----------------------------------
db = load_dataset(DATASETS[selected])

timesteps = len(db.getTimesteps())
max_time = timesteps - 1

time = st.slider("Time", 0, max_time, 0, step=10)
depth = st.slider("Depth", 0, 89, 0)
quality = st.slider("Quality", -12, 0, -8)

render = st.button("🌊 Render")

# ----------------------------------
# PLOT
# ----------------------------------
if render:

    data, lat, lon = extract_region(
        DATASETS[selected],
        lat_center,
        lon_center,
        lat_range,
        lon_range,
        time=time,
        depth=depth,
        quality=quality
    )

    fig, ax = plt.subplots(figsize=(7, 5))

    im = ax.imshow(
        data,
        cmap="turbo",
        origin="lower",
        extent=[lon.min(), lon.max(), lat.min(), lat.max()]
    )

    plt.colorbar(im, ax=ax)

    ax.set_title(f"{selected} | {region_name} | t={time} | depth={depth}")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")

    st.pyplot(fig)