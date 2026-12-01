import sys
import os
import re
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import AutoMinorLocator, FuncFormatter

# Classic Saturated (tab10) palette with light gray, yellow-green, and pale pink removed
CLASSIC_SATURATED_PALETTE = [
    '#1F77B4',  # Saturated Blue
    '#FF7F0E',  # Bright Orange
    '#2CA02C',  # Saturated Green
    '#D62728',  # Pure Red
    '#9467BD',  # Medium Purple
    '#8C564B',  # Chestnut Brown
    '#008B8B',  # Deep Cyan-Teal
]

def parse_info(filepath):
    """
    Identifies spectrum type ('ROA' or 'RAM'), extracts gamma value from
    '..._{gamma}_scaledToExp', and flags experimental spectra.
    """
    basename = os.path.splitext(os.path.basename(filepath))[0]
    upper_name = basename.upper()

    if 'ROA' in upper_name:
        spec_type = 'ROA'
    elif 'RAM' in upper_name:
        spec_type = 'RAM'
    else:
        spec_type = None

    match = re.search(r'(\d+)_scaledToExp', basename)
    if match:
        gamma_val = int(match.group(1))
        is_exp = False
    else:
        gamma_val = -1
        is_exp = True

    return spec_type, gamma_val, is_exp

def format_one_digit_exp(x, pos):
    """
    Formats y-ticks in scientific notation with 1 decimal place and a single-digit exponent
    (e.g., 2.4e+4, 0.0e+0, -2.4e+4).
    """
    if np.isclose(x, 0.0):
        return "0.0e+0"
    s = f"{x:.1e}"
    mantissa, exp = s.split('e')
    sign = exp[0]
    exponent_num = int(exp[1:])
    return f"{mantissa}e{sign}{exponent_num}"

def auto_scale_group(spectra_list):
    """
    Independently detects and scales down any dominant spectrum (>2.5x median peak)
    within a given spectral group (ROA or RAM).
    """
    if not spectra_list:
        return
    all_peaks = [d['max_peak'] for d in spectra_list]
    median_peak = np.median(all_peaks)

    for d in spectra_list:
        d['scale_factor'] = None
        if median_peak > 0 and d['max_peak'] > 2.5 * median_peak:
            scale_factor = round(median_peak / d['max_peak'], 2)
            d['y'] = d['y'] * scale_factor
            d['scale_factor'] = scale_factor

def main():
    files = sys.argv[1:]
    if not files:
        print("Usage: python plotSeveralGamma_spectra.py <ROA and RAM files...>")
        sys.exit(1)

    xmin, xmax = 200, 1000
    roa_data = []
    ram_data = []

    # Step 1: Load and categorize all files
    for filepath in files:
        try:
            spec_type, gamma_val, is_exp = parse_info(filepath)
            if spec_type is None:
                print(f"Warning: Skipping '{filepath}' (neither 'ROA' nor 'RAM' found in filename).")
                continue

            data = np.loadtxt(filepath)
            x, y = data[:, 0], data[:, 1]
            mask = (x >= xmin) & (x <= xmax)
            entry = {
                'filepath': filepath,
                'spec_type': spec_type,
                'x': x,
                'y': y,
                'max_peak': np.max(np.abs(y[mask])) if np.any(mask) else 0,
                'gamma_val': gamma_val,
                'is_exp': is_exp,
                'scale_factor': None
            }

            if spec_type == 'ROA':
                roa_data.append(entry)
            else:
                ram_data.append(entry)
        except Exception as e:
            print(f"Warning: Could not load '{filepath}': {e}")

    if not roa_data and not ram_data:
        sys.exit(1)

    # Sort each group: Experiment first, then ascending Gamma
    roa_data.sort(key=lambda d: (not d['is_exp'], d['gamma_val']))
    ram_data.sort(key=lambda d: (not d['is_exp'], d['gamma_val']))

    # Step 2: Independently auto-scale outliers in ROA and Raman panels
    auto_scale_group(roa_data)
    auto_scale_group(ram_data)

    # Step 3: Map each unique Gamma value to a distinct Classic Saturated color
    unique_gammas = sorted({
        d['gamma_val'] for d in (roa_data + ram_data) if not d['is_exp']
    })
    gamma_color_map = {
        g: CLASSIC_SATURATED_PALETTE[i % len(CLASSIC_SATURATED_PALETTE)]
        for i, g in enumerate(unique_gammas)
    }

    # Step 4: Create flush stacked figure (hspace=0 eliminates vertical gap)
    fig, (ax_roa, ax_ram) = plt.subplots(
        2, 1, figsize=(10, 7.5), dpi=300, sharex=True,
        gridspec_kw={'hspace': 0}
    )
    fig.patch.set_facecolor('white')

    # --- Plot Top Panel: ROA ---
    ax_roa.set_facecolor('white')
    ax_roa.axhline(0, color='black', linestyle='--', linewidth=1.0, zorder=1)
    roa_y = []
    for idx, d in enumerate(roa_data):
        mask = (d['x'] >= xmin) & (d['x'] <= xmax)
        roa_y.extend(d['y'][mask])
        if d['is_exp']:
            ax_roa.plot(d['x'], d['y'], color='black', linestyle='--', linewidth=2.2, zorder=100)
        else:
            ax_roa.plot(d['x'], d['y'], color=gamma_color_map[d['gamma_val']],
                        linestyle='-', linewidth=1.6, zorder=2 + idx)

    ax_roa.set_ylabel(r'$I_\mathrm{R} - I_\mathrm{L}$', fontsize=16)
    if roa_y:
        max_abs = max(abs(min(roa_y)), abs(max(roa_y))) * 1.05
        ax_roa.set_ylim(-max_abs, max_abs)
        y_tick_val = max_abs * 0.70
        ax_roa.set_yticks([-y_tick_val, 0, y_tick_val])

    # --- Plot Bottom Panel: Raman ---
    ax_ram.set_facecolor('white')
    ram_y = []
    for idx, d in enumerate(ram_data):
        mask = (d['x'] >= xmin) & (d['x'] <= xmax)
        ram_y.extend(d['y'][mask])
        if d['is_exp']:
            ax_ram.plot(d['x'], d['y'], color='black', linestyle='--', linewidth=2.2, zorder=100)
        else:
            ax_ram.plot(d['x'], d['y'], color=gamma_color_map[d['gamma_val']],
                        linestyle='-', linewidth=1.6, zorder=2 + idx)

    ax_ram.set_ylabel(r'$I_\mathrm{R} + I_\mathrm{L}$', fontsize=16)
    ax_ram.set_xlabel(r'$\nu\ (\mathrm{cm}^{-1})$', fontsize=16)
    if ram_y:
        y_max = max(ram_y) * 1.05
        ax_ram.set_ylim(0, y_max)
        ax_ram.set_yticks([0, y_max * 0.85])

    # Step 5: Format ticks, borders, and y-axis alignment across both subplots
    x_ticks = np.arange(xmin, xmax + 1, 200)
    ax_ram.set_xticks(x_ticks)
    ax_ram.set_xlim(xmin, xmax)

    for ax in (ax_roa, ax_ram):
        ax.yaxis.set_major_formatter(FuncFormatter(format_one_digit_exp))
        ax.tick_params(axis='both', which='major', direction='in', length=6, width=1.5,
                       top=True, right=True, labelsize=14)
        ax.tick_params(axis='both', which='minor', direction='in', length=3, width=1.0,
                       top=True, right=True)
        ax.xaxis.set_minor_locator(AutoMinorLocator(2))
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
        for spine in ax.spines.values():
            spine.set_linewidth(1.6)
            spine.set_color('black')

    fig.align_ylabels([ax_roa, ax_ram])

    # Step 6: Build unified top legend
    legend_handles = []
    has_exp = any(d['is_exp'] for d in (roa_data + ram_data))
    if has_exp:
        roa_exp_scale = next((d['scale_factor'] for d in roa_data if d['is_exp']), None)
        ram_exp_scale = next((d['scale_factor'] for d in ram_data if d['is_exp']), None)

        if roa_exp_scale and ram_exp_scale and roa_exp_scale != ram_exp_scale:
            exp_label = rf'Experiment (ROA $\times {roa_exp_scale}$, RAM $\times {ram_exp_scale}$)'
        elif roa_exp_scale or ram_exp_scale:
            factor = roa_exp_scale or ram_exp_scale
            exp_label = rf'Experiment ($\times {factor}$)'
        else:
            exp_label = 'Experiment'

        legend_handles.append(
            Line2D([0], [0], color='black', linestyle='--', linewidth=2.2, label=exp_label)
        )

    for g in unique_gammas:
        roa_g_scale = next((d['scale_factor'] for d in roa_data if d['gamma_val'] == g), None)
        ram_g_scale = next((d['scale_factor'] for d in ram_data if d['gamma_val'] == g), None)

        if roa_g_scale and ram_g_scale and roa_g_scale != ram_g_scale:
            g_label = rf'$\Gamma = {g}$ (ROA $\times {roa_g_scale}$, RAM $\times {ram_g_scale}$)'
        elif roa_g_scale or ram_g_scale:
            factor = roa_g_scale or ram_g_scale
            g_label = rf'$\Gamma = {g}$ ($\times {factor}$)'
        else:
            g_label = rf'$\Gamma = {g}$'

        legend_handles.append(
            Line2D([0], [0], color=gamma_color_map[g], linestyle='-', linewidth=1.6, label=g_label)
        )

    ncol = min(len(legend_handles), 6)
    ax_roa.legend(
        handles=legend_handles, loc='lower center', bbox_to_anchor=(0.5, 1.02),
        ncol=ncol, frameon=False, fontsize=13, handlelength=1.8, columnspacing=1.2
    )

    fig.subplots_adjust(hspace=0)
    plt.savefig('raman_difference_spectra.png', dpi=300, bbox_inches='tight')
    print("Plot saved to raman_difference_spectra.png")

if __name__ == '__main__':
    main()