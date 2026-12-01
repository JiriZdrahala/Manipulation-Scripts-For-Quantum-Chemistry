import sys
import os
import re
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator, FuncFormatter

def parse_info(filepath):
    """
    Parses label, gamma value, and experimental flag.
    Target gamma pattern: ..._{gamma}_scaledToExp
    Experimental files: ROA_SCP, RAM_SCP, or any file without '_scaledToExp'.
    """
    basename = os.path.splitext(os.path.basename(filepath))[0]
    
    # Matches integer digits immediately preceding '_scaledToExp'
    match = re.search(r'(\d+)_scaledToExp', basename)
    
    if match:
        gamma_val = int(match.group(1))
        label = rf'$\Gamma = {gamma_val}$'
        is_exp = False
    else:
        gamma_val = -1
        label = 'Experiment'
        is_exp = True
        
    return label, gamma_val, is_exp

def format_one_digit_exp(x, pos):
    """
    Formats y-ticks in scientific notation with 1 decimal place and a single-digit exponent
    (e.g., 1.2e+0 instead of 1.2e+00).
    """
    s = f"{x:.1e}"
    mantissa, exp = s.split('e')
    sign = exp[0]
    exponent_num = int(exp[1:])
    return f"{mantissa}e{sign}{exponent_num}"

def main():
    files = sys.argv[1:]
    
    if not files:
        print("Usage: python plotSeveralGamma_spectra.py file1.txt file2.txt ... exp_file.prn")
        sys.exit(1)

    fig, ax = plt.subplots(figsize=(10, 4.5), dpi=300)
    fig.patch.set_facecolor('white')
    ax.set_facecolor('white')

    xmin, xmax = 200, 1000

    # Step 1: Load all spectra within the x-range
    loaded_data = []
    for filepath in files:
        try:
            data = np.loadtxt(filepath)
            x, y = data[:, 0], data[:, 1]
            mask = (x >= xmin) & (x <= xmax)
            label, gamma_val, is_exp = parse_info(filepath)
            loaded_data.append({
                'filepath': filepath,
                'x': x,
                'y': y,
                'max_peak': np.max(np.abs(y[mask])) if np.any(mask) else 0,
                'label': label,
                'gamma_val': gamma_val,
                'is_exp': is_exp
            })
        except Exception as e:
            print(f"Warning: Could not load '{filepath}': {e}")

    if not loaded_data:
        sys.exit(1)

    # Separate experimental vs gamma spectra & sort gamma spectra numerically
    exp_spectra = [d for d in loaded_data if d['is_exp']]
    gamma_spectra = [d for d in loaded_data if not d['is_exp']]
    gamma_spectra.sort(key=lambda d: d['gamma_val'])
    
    all_spectra = exp_spectra + gamma_spectra

    # Truncated 'plasma' colormap (0.0 to 0.82) to avoid low-contrast bright yellow on white
    n_gamma = len(gamma_spectra)
    base_cmap = plt.get_cmap('plasma')
    if n_gamma > 1:
        gamma_colors = [base_cmap(val) for val in np.linspace(0.0, 0.82, n_gamma)]
    elif n_gamma == 1:
        gamma_colors = [base_cmap(0.0)]
    else:
        gamma_colors = []

    # Step 2: Automatic outlier scaling logic
    all_peaks = [d['max_peak'] for d in all_spectra]
    median_peak = np.median(all_peaks)

    for d in all_spectra:
        if median_peak > 0 and d['max_peak'] > 2.5 * median_peak:
            scale_factor = median_peak / d['max_peak']
            scale_factor = round(scale_factor, 2)
            d['y'] = d['y'] * scale_factor
            d['label'] += f' ($\\times {scale_factor}$)'

    # Step 3: Plot spectra
    all_y = []
    gamma_idx = 0
    for d in all_spectra:
        mask = (d['x'] >= xmin) & (d['x'] <= xmax)
        all_y.extend(d['y'][mask])
        
        if d['is_exp']:
            color = 'black'
            linestyle = '--'
            linewidth = 2.6
            zorder = 100
        else:
            color = gamma_colors[gamma_idx]
            linestyle = '-'
            linewidth = 2.0
            zorder = 2 + gamma_idx
            gamma_idx += 1

        ax.plot(d['x'], d['y'], label=d['label'], color=color, 
                linestyle=linestyle, linewidth=linewidth, zorder=zorder)

    # X-axis label and major ticks strictly every 200 units
    ax.set_xlabel(r'$\nu\ (\mathrm{cm}^{-1})$', fontsize=16)
    x_ticks = np.arange(xmin, xmax + 1, 200)
    ax.set_xticks(x_ticks)
    ax.set_xlim(xmin, xmax)

    # Step 4: Detect Raman (non-negative) vs ROA (signed) and configure Y-axis
    if all_y:
        is_raman = min(all_y) >= 0
        if is_raman:
            # Raman: 0 to max, 2 ticks (0 and 15% inset from top edge)
            y_max = max(all_y) * 1.05
            ax.set_ylim(0, y_max)
            ax.set_yticks([0, y_max * 0.85])
            ax.set_ylabel(r'$I_\mathrm{R} \text{ } + \text{ } I_\mathrm{L}$', fontsize=16)
        else:
            # ROA: symmetric around 0, baseline at y=0, 3 ticks
            ax.axhline(0, color='black', linestyle='--', linewidth=1.0, zorder=1)
            max_abs = max(abs(min(all_y)), abs(max(all_y))) * 1.05
            ax.set_ylim(-max_abs, max_abs)
            y_tick_val = max_abs * 0.70
            ax.set_yticks([-y_tick_val, 0, y_tick_val])
            ax.set_ylabel(r'$I_\mathrm{R} \text{ } - \text{ } I_\mathrm{L}$', fontsize=16)
    else:
        ax.set_ylabel(r'$I_\mathrm{R} \text{ } - \text{ } I_\mathrm{L}$', fontsize=16)

    # Custom formatter for single-digit exponent scientific notation
    ax.yaxis.set_major_formatter(FuncFormatter(format_one_digit_exp))

    # Thicker inward ticks and plot borders
    ax.tick_params(axis='both', which='major', direction='in', length=6, width=2.0,
                   top=True, right=True, labelsize=14)
    ax.tick_params(axis='both', which='minor', direction='in', length=3, width=1.5,
                   top=True, right=True)
    
    ax.xaxis.set_minor_locator(AutoMinorLocator(2))
    ax.yaxis.set_minor_locator(AutoMinorLocator(2))

    for spine in ax.spines.values():
        spine.set_linewidth(2.0)
        spine.set_color('black')

    # Borderless legend centered above plotting frame
    ncol = min(len(all_spectra), 11)
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.02),
              ncol=ncol, frameon=False, fontsize=15, handlelength=1.8, columnspacing=1.2)
        
    plt.tight_layout()
    plt.savefig('raman_difference_spectra.png', dpi=300, bbox_inches='tight')
    print("Plot saved to raman_difference_spectra.png")

if __name__ == '__main__':
    main()