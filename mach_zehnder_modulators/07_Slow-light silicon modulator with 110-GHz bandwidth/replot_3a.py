"""Step 3a: side-by-side replots of digitized CSV data vs original figure images.

Produces one PNG per figure pair, layout = [original on left | replotted CSV on right].
Skips figures whose CSV is known-broken (img-8, img-22, img-23) — see csv_audit.md.
"""
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
from pathlib import Path

ROOT = Path(__file__).parent
BASE = "07_Slow-light silicon modulator with 110-GHz bandwidth - Han et al"

C = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728']

def pair(img_id, csv_suffix, title, plot_fn, ncols_csv=1):
    fig = plt.figure(figsize=(12, 4.5))
    ax_orig = fig.add_subplot(1, 2, 1)
    ax_orig.imshow(mpimg.imread(ROOT / f"{BASE}_img-{img_id}.png"))
    ax_orig.set_title(f"Original Fig (img-{img_id})", fontsize=10)
    ax_orig.axis('off')
    ax_data = fig.add_subplot(1, 2, 2)
    df = pd.read_csv(ROOT / f"{BASE}_img-{img_id}{csv_suffix}")
    plot_fn(ax_data, df)
    ax_data.set_title(f"Digitized — {title}", fontsize=10)
    ax_data.grid(alpha=0.3)
    fig.tight_layout()
    out = ROOT / f"replot_3a_img-{img_id}.png"
    fig.savefig(out, dpi=120, bbox_inches='tight')
    plt.close(fig)
    print(f"wrote {out.name}")

def p_img2(ax, df):
    for sid, grp in df.groupby('series_id'):
        ax.scatter(grp['ka/2pi'], grp['frequency_(a/lambda)'], s=2, color=C[int(sid) % 4], label=f's{int(sid)}')
    ax.set_xlabel('ka/2π'); ax.set_ylabel('frequency (a/λ)'); ax.legend(fontsize=8)

def p_img4(ax, df):
    labels = ['mid-gap', 'TE-A', 'TE-B', 's3']
    for sid, grp in df.groupby('series_id'):
        ax.scatter(grp['kL_over_pi'], grp['wavelength_nm'], s=4, color=C[int(sid) % 4], label=labels[int(sid)])
    ax.set_xlabel('kL/π'); ax.set_ylabel('wavelength (nm)'); ax.legend(fontsize=8)

def p_img5(ax, df):
    labels = ['TE-B win', 'TE-A win', 'Mid-gap', 's3']
    for sid, grp in df.groupby('series_id'):
        ax.scatter(grp['wavelength'], grp['transmission'], s=2, color=C[int(sid) % 4], label=labels[int(sid)], alpha=0.6)
    ax.set_xlabel('λ (nm)'); ax.set_ylabel('T (dB)'); ax.legend(fontsize=8)

def p_img6(ax, df):
    ax.scatter(df['wavelength_nm'], df['group_index_ng'], s=4, color=C[2], alpha=0.5)
    ax.axhline(6.1, color='red', ls='--', lw=1, label='paper: n_g=6.1')
    ax.set_xlabel('λ (nm)'); ax.set_ylabel('n_g'); ax.set_xlim(1540, 1560); ax.set_ylim(0, 22); ax.legend(fontsize=8)

def p_img11(ax, df):
    labels = ['Low doping', 'Med doping', 'High doping']
    for sid, grp in df.groupby('series_id'):
        gs = grp.sort_values('voltage_V')
        ax.plot(gs['voltage_V'], gs['efficiency_factor'], color=C[int(sid)], lw=1.5, label=labels[int(sid)])
    ax.axhline(0.013, color='red', ls=':', lw=1, label='design 0.013 π/V')
    ax.axvline(4.0, color='gray', ls=':', lw=1)
    ax.set_xlabel('V (V)'); ax.set_ylabel('η (π/V)'); ax.legend(fontsize=8)

def p_img12(ax, df):
    labels = ['Low doping', 'Med doping', 'High doping']
    for sid, grp in df.groupby('series_id'):
        gs = grp.sort_values('voltage_V')
        gs = gs[gs['electrical_bandwidth_BW_E'] < 310]
        ax.plot(gs['voltage_V'], gs['electrical_bandwidth_BW_E'], color=C[int(sid)], lw=1.5, label=labels[int(sid)])
    ax.axhline(200, color='red', ls=':', lw=1, label='design 200 GHz')
    ax.axvline(4.0, color='gray', ls=':', lw=1)
    ax.set_xlabel('V (V)'); ax.set_ylabel('BW_E (GHz)'); ax.set_ylim(0, 310); ax.legend(fontsize=8)

def p_img13(ax, df):
    labels = ['~100 μm', '~150 μm', '~200 μm', '~300 μm']
    for sid, grp in df.groupby('series_id'):
        gs = grp.sort_values('frequency')
        ax.plot(gs['frequency'], gs['normalized_S21'], color=C[int(sid)], lw=1.5, label=labels[int(sid)])
    ax.axhline(-3, color='gray', ls=':', lw=1)
    ax.axvline(200, color='red', ls=':', lw=1)
    ax.set_xlabel('f (GHz)'); ax.set_ylabel('norm. S21 (dB)'); ax.legend(fontsize=8)

def p_img18(ax, df):
    labels = ['Measured', 'Fitted']
    for sid, grp in df.groupby('series_id'):
        gs = grp.sort_values('frequency')
        ax.plot(gs['frequency'], gs['EO_response_S21'], color=C[int(sid)*3], lw=1.5, label=labels[int(sid)])
    ax.axhline(-3, color='gray', ls=':', lw=1, label='-3 dB')
    ax.axvline(110, color='red', ls=':', lw=1, label='110 GHz')
    ax.set_xlabel('f (GHz)'); ax.set_ylabel('S21 (dB)'); ax.legend(fontsize=8)

def p_img19(ax, df):
    labels = ['Experiment', 'Designed']
    for sid, grp in df.groupby('series_id'):
        gs = grp.sort_values('wavelength_nm')
        ax.scatter(gs['wavelength_nm'], gs['transmission_dB'], s=4, color=C[int(sid)*3], label=labels[int(sid)], alpha=0.7)
    ax.axhline(-3, color='gray', ls=':', lw=1, label='-3 dB ref')
    ax.set_xlabel('λ (nm)'); ax.set_ylabel('T (dB, normalized)'); ax.set_xlim(1540, 1560); ax.legend(fontsize=8)

if __name__ == "__main__":
    pair(2,  "_plot_data.csv",        "Fig 1B band structure",   p_img2)
    pair(4,  "_plot_data.csv",        "Fig 1D supercell dispersions", p_img4)
    pair(5,  "_plot_data.csv",        "Fig 1E transmission spectra",  p_img5)
    pair(6,  "_plot_data_FIXED.csv",  "Fig 1F group index (FIXED)",   p_img6)
    pair(11, "_plot_data.csv",        "Fig 2E efficiency vs V",       p_img11)
    pair(12, "_plot_data.csv",        "Fig 2F BW_E vs V",             p_img12)
    pair(13, "_plot_data.csv",        "Fig 2G electrode loss",        p_img13)
    pair(18, "_plot_data.csv",        "Fig 4D S21 EO bandwidth",      p_img18)
    pair(19, "_plot_data.csv",        "Fig 4C passband zoom",         p_img19)
    print("\nReplot 3a done.")
