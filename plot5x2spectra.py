#!/usr/bin/env python

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.lines import Line2D


def resolve_path(raw_path):
    """Unescapes Cygwin '\\@' and resolves '/cygdrive/<drive>/' if run on native Windows."""
    path = raw_path.strip().replace(r'\@', '@')
    if os.name == 'nt' and path.startswith('/cygdrive/') and not os.path.exists(path):
        parts = path.split('/')
        if len(parts) > 3 and len(parts[2]) == 1:
            drive = parts[2].upper()
            path = f"{drive}:/" + "/".join(parts[3:])
    return path


def load_spectrum(filepath):
    """Loads two-column whitespace-separated spectral data (wavenumber, intensity)."""
    resolved = resolve_path(filepath)
    if not os.path.exists(resolved):
        raise FileNotFoundError(f"Spectral file not found: '{resolved}'")

    data = np.loadtxt(resolved)
    if data.ndim != 2 or data.shape[1] < 2:
        raise ValueError(f"File '{resolved}' must contain at least 2 columns (x, y).")

    return data[:, 0], data[:, 1]


def parse_input_file(config_path):
    """
    Parses element blocks with per-element excitation wavelengths (e.g. varied_W.txt).
    Expected repeating 12-line blocks per element:
      0: Element symbol
      1: Excitation wavelength (nm)
      2: Exp RAM path
      3: Exp ROA path
      4: FFR RAM path
      5: FFR RAM SI
      6: FFR ROA path
      7: FFR ROA SI
      8: noFFR RAM path
      9: noFFR RAM SI
      10: noFFR ROA path
      11: noFFR ROA SI
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Input file '{config_path}' not found.")

    with open(config_path, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip()]

    if len(lines) < 12 or len(lines) % 12 != 0:
        raise ValueError(
            f"Expected element blocks of 12 lines each, got {len(lines)} non-empty lines."
        )

    elements_data = []
    for i in range(0, len(lines), 12):
        chunk = lines[i:i + 12]
        elements_data.append({
            'element': chunk[0],
            'wavelength': chunk[1],
            'exp_ram': chunk[2],
            'exp_roa': chunk[3],
            'ffr_ram': chunk[4],
            'si_ffr_ram': float(chunk[5]),
            'ffr_roa': chunk[6],
            'si_ffr_roa': float(chunk[7]),
            'noffr_ram': chunk[8],
            'si_noffr_ram': float(chunk[9]),
            'noffr_roa': chunk[10],
            'si_noffr_roa': float(chunk[11]),
        })

    return elements_data


def make_scale_formatter(exponent):
    """Creates a Y-axis tick formatter scaled by 10**exponent with 2 decimal places."""
    scale = 10.0 ** exponent

    def _formatter(val, pos):
        if np.isclose(val, 0.0):
            return "0.00"
        return f"{val / scale:.2f}"

    return ticker.FuncFormatter(_formatter)


def configure_independent_yaxis(ax, xy_pairs, is_roa, scale_xmin, scale_xmax, ylabel_str, is_right=False):
    """
    Scales an individual panel's Y-axis strictly from data in [scale_xmin, scale_xmax],
    formats ticks by its own power-of-10 exponent, places tick labels on the outer edge,
    and places the power-of-10 scaling factor in the upper-left corner of the box.
    """
    scaled_arrays = []
    for x_arr, y_arr in xy_pairs:
        mask = (x_arr >= scale_xmin) & (x_arr <= scale_xmax)
        if np.any(mask):
            scaled_arrays.append(y_arr[mask])

    all_scaled = np.concatenate(scaled_arrays) if scaled_arrays else np.array([0.0, 1.0])
    max_abs = np.max(np.abs(all_scaled))
    exponent = int(np.floor(np.log10(max_abs))) if max_abs > 0 else 0

    if is_roa:
        ax.axhline(0, color='black', linestyle='-', linewidth=0.6, alpha=0.5, zorder=1)
        lim = max_abs * 1.12 if max_abs > 0 else 1.0
        ax.set_ylim(-lim, lim)
    else:
        y_min = min(0.0, float(np.min(all_scaled)))
        y_max = float(np.max(all_scaled))
        y_range = (y_max - y_min) if y_max > y_min else 1.0
        ax.set_ylim(y_min - 0.03 * y_range, y_max + 0.14 * y_range)

    ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=3, prune='both'))
    ax.yaxis.set_major_formatter(make_scale_formatter(exponent))
    ax.set_ylabel(ylabel_str, fontsize=10)

    if is_right:
        ax.yaxis.set_label_position('right')
        ax.tick_params(
            axis='y', which='both', left=True, right=True,
            labelleft=False, labelright=True
        )
    else:
        ax.yaxis.set_label_position('left')
        ax.tick_params(
            axis='y', which='both', left=True, right=True,
            labelleft=True, labelright=False
        )

    # Upper-left corner inside each box with a white background box so curves never obscure it
    scale_bbox = dict(boxstyle='round,pad=0.15', facecolor='white', edgecolor='none', alpha=0.8)
    ax.text(
        0.03, 0.93, rf"$\times 10^{{{exponent}}}$",
        transform=ax.transAxes, fontsize=8.5,
        va='top', ha='left', bbox=scale_bbox, zorder=7
    )

    return exponent


def slice_spectrum_with_boundary(x, y, x_bound, side='left'):
    """
    Slices (x, y) to x <= x_bound ('left') or x >= x_bound ('right'), inserting an exact
    linearly interpolated boundary point at x_bound so curves meet the break cleanly.
    """
    order = np.argsort(x)
    x_sorted = x[order]
    y_sorted = y[order]

    if side == 'left':
        mask = x_sorted <= x_bound
        xs, ys = x_sorted[mask], y_sorted[mask]
        if xs.size > 0 and xs[-1] < x_bound and x_sorted[-1] > x_bound:
            y_interp = np.interp(x_bound, x_sorted, y_sorted)
            xs = np.append(xs, x_bound)
            ys = np.append(ys, y_interp)
    else:
        mask = x_sorted >= x_bound
        xs, ys = x_sorted[mask], y_sorted[mask]
        if xs.size > 0 and xs[0] > x_bound and x_sorted[0] < x_bound:
            y_interp = np.interp(x_bound, x_sorted, y_sorted)
            xs = np.insert(xs, 0, x_bound)
            ys = np.insert(ys, 0, y_interp)

    return xs, ys


def plot_split_cu_calc(ax_calc, x_ffr, y_ffr, x_noffr, y_noffr, is_roa, xmin=0, xmax=1800, split_x=700):
    """
    Plots the Cu calculation panel split at split_x (700 cm^-1):
      - [0, 700] cm^-1: normal unzoomed scale
      - Vertical dashed break line at 700 cm^-1
      - [700, 1800] cm^-1: full-height zoomed region preserving exact horizontal wavenumber alignment,
        with no Y-ticks and the integer zoom factor annotated beside the dashed break line.
    """
    # Left segment [0, 700] cm^-1 on main ax_calc
    x_noffr_l, y_noffr_l = slice_spectrum_with_boundary(x_noffr, y_noffr, split_x, side='left')
    x_ffr_l, y_ffr_l = slice_spectrum_with_boundary(x_ffr, y_ffr, split_x, side='left')

    ax_calc.plot(x_noffr_l, y_noffr_l, color='blue', linestyle='-', linewidth=1.7, alpha=0.85, zorder=2)
    ax_calc.plot(x_ffr_l, y_ffr_l, color='red', linestyle='-', linewidth=1.1, alpha=1.0, zorder=3)

    # Right segment [700, 1800] cm^-1 in full-height aligned sub-axes
    x_noffr_r, y_noffr_r = slice_spectrum_with_boundary(x_noffr, y_noffr, split_x, side='right')
    x_ffr_r, y_ffr_r = slice_spectrum_with_boundary(x_ffr, y_ffr, split_x, side='right')

    main_ymin, main_ymax = ax_calc.get_ylim()
    main_span = main_ymax - main_ymin

    if is_roa:
        target_half = np.max(np.abs(y_ffr_r)) * 1.15 if y_ffr_r.size > 0 else 1.0
        target_span = 2.0 * target_half
        zoom_factor = max(2, int(round(main_span / target_span))) if target_span > 0 else 2
    else:
        target_top = float(np.max(y_ffr_r)) * 1.15 if y_ffr_r.size > 0 else 1.0
        zoom_factor = max(2, int(round(main_ymax / target_top))) if target_top > 0 else 2

    zoom_ylim = (main_ymin / zoom_factor, main_ymax / zoom_factor)

    frac_start = (split_x - xmin) / float(xmax - xmin)
    frac_width = (xmax - split_x) / float(xmax - xmin)

    ax_zoom = ax_calc.inset_axes([frac_start, 0.0, frac_width, 1.0], zorder=4)
    ax_zoom.patch.set_alpha(0.0)

    ax_zoom.plot(x_noffr_r, y_noffr_r, color='blue', linestyle='-', linewidth=1.7, alpha=0.85, zorder=2)
    ax_zoom.plot(x_ffr_r, y_ffr_r, color='red', linestyle='-', linewidth=1.1, alpha=1.0, zorder=3)

    ax_zoom.set_xlim(split_x, xmax)
    ax_zoom.set_ylim(*zoom_ylim)

    # Hide inset spines and ticks so outer panel border & X-ticks remain seamless
    for spine in ax_zoom.spines.values():
        spine.set_visible(False)
    ax_zoom.set_xticks([])
    ax_zoom.set_yticks([])

    # Vertical dashed break line at 700 cm^-1
    ax_calc.axvline(split_x, color='black', linestyle='--', linewidth=1.1, zorder=6)

    # Integer zoom factor placed directly beside the breaking vertical line
    zoom_bbox = dict(boxstyle='round,pad=0.15', facecolor='white', edgecolor='none', alpha=0.75)
    ax_calc.text(
        frac_start + 0.02, 0.93, f"{zoom_factor}x",
        transform=ax_calc.transAxes, fontsize=9, fontweight='bold',
        va='top', ha='left', bbox=zoom_bbox, zorder=7
    )


def plot_5x2_grid(elements_data, is_roa, output_filename, xmin=0, xmax=1800, scale_xmin=300, scale_xmax=1800):
    """
    Generates a flush 5x2 grid (Left: Calculations, Right: Experiment) for RAM or ROA.
    Y-scaling focuses on FFR (left) and Experiment (right) within [300, 1800] cm^-1,
    with a vertical break and full-height zoom-in from 700-1800 cm^-1 on the Cu calculation panel.
    """
    n_rows = len(elements_data)
    fig_width = (8.0 * 2) / 2.54
    fig_height = (4.0 * n_rows) / 2.54

    fig, axes = plt.subplots(
        nrows=n_rows,
        ncols=2,
        figsize=(fig_width, fig_height),
        gridspec_kw={'hspace': 0, 'wspace': 0}
    )
    if n_rows == 1:
        axes = np.array([axes])

    fig.patch.set_facecolor('white')

    ylabel_str = r"$\mathit{I_R - I_L}$" if is_roa else r"$\mathit{I_R + I_L}$"

    for row_idx, item in enumerate(elements_data):
        ax_calc = axes[row_idx, 0]
        ax_exp = axes[row_idx, 1]

        if is_roa:
            exp_path = item['exp_roa']
            ffr_path = item['ffr_roa']
            noffr_path = item['noffr_roa']
            si_ffr = item['si_ffr_roa']
            si_noffr = item['si_noffr_roa']
        else:
            exp_path = item['exp_ram']
            ffr_path = item['ffr_ram']
            noffr_path = item['noffr_ram']
            si_ffr = item['si_ffr_ram']
            si_noffr = item['si_noffr_ram']

        x_exp, y_exp = load_spectrum(exp_path)
        x_ffr, y_ffr = load_spectrum(ffr_path)
        x_noffr, y_noffr = load_spectrum(noffr_path)

        # Scale Calculation Y-axis strictly on FFR over [300, 1800] cm^-1
        configure_independent_yaxis(
            ax_calc, [(x_ffr, y_ffr)],
            is_roa=is_roa, scale_xmin=scale_xmin, scale_xmax=scale_xmax,
            ylabel_str=ylabel_str, is_right=False
        )
        # Scale Experiment Y-axis over [300, 1800] cm^-1 on outer right edge
        configure_independent_yaxis(
            ax_exp, [(x_exp, y_exp)],
            is_roa=is_roa, scale_xmin=scale_xmin, scale_xmax=scale_xmax,
            ylabel_str=ylabel_str, is_right=True
        )

        # Left column: Calculations (Cu uses split zoom-in at 700 cm^-1; others plot full range)
        if item['element'].strip().lower() == 'cu':
            plot_split_cu_calc(ax_calc, x_ffr, y_ffr, x_noffr, y_noffr, is_roa=is_roa, xmin=xmin, xmax=xmax, split_x=700)
        else:
            ax_calc.plot(x_noffr, y_noffr, color='royalblue', linestyle='-', linewidth=1.7, alpha=0.85, zorder=2)
            ax_calc.plot(x_ffr, y_ffr, color='red', linestyle='-', linewidth=1.1, alpha=1.0, zorder=3)

        # Right column: Experiment (black)
        ax_exp.plot(x_exp, y_exp, color='black', linestyle='-', linewidth=1.4, zorder=2)

        # SI values formatted to 2 decimal places in top-right corner of left column
        si_bbox = dict(boxstyle='round,pad=0.15', facecolor='white', edgecolor='none', alpha=0.75)
        ax_calc.text(
            0.97, 0.93, f"SOS + CP: {si_ffr:.2f}",
            transform=ax_calc.transAxes, fontsize=8.5, color='red',
            va='top', ha='right', bbox=si_bbox, zorder=7
        )
        noffrtext = "7 states"
        if item['element'].strip().lower() == 'cu':
            noffrtext = "12 states"
        ax_calc.text(
            0.97, 0.77, f"{noffrtext}: {si_noffr:.2f}",
            transform=ax_calc.transAxes, fontsize=8.5, color='blue',
            va='top', ha='right', bbox=si_bbox, zorder=7
        )

        # Common X-axis and tick formatting
        is_bottom_row = (row_idx == n_rows - 1)
        for col_idx, ax in enumerate((ax_calc, ax_exp)):
            ax.set_facecolor('white')
            ax.set_xlim(xmin, xmax)
            ax.grid(False)

            if col_idx == 0:
                ax.set_xticks([0, 600, 1200])
            else:
                ax.set_xticks([0, 600, 1200, 1800])

            # Minor ticks every 100 cm^-1 (6 intervals per 600 cm^-1 major tick spacing)
            ax.xaxis.set_minor_locator(ticker.AutoMinorLocator(3))

            ax.tick_params(
                axis='both', which='major', direction='in',
                top=True, right=True, labelsize=9,
                labelbottom=is_bottom_row
            )
            ax.tick_params(
                axis='both', which='minor', direction='in',
                top=True, right=True
            )

    axes[-1, 0].set_xlabel(r"Wavenumber / $\mathrm{cm^{-1}}$", fontsize=10)
    axes[-1, 1].set_xlabel(r"Wavenumber / $\mathrm{cm^{-1}}$", fontsize=10)

    fig.align_ylabels(axes[:, 0])
    fig.align_ylabels(axes[:, 1])

    # Shared top legend
    legend_handles = [
        Line2D([0], [0], color='red', linestyle='-', linewidth=1.3, label='SOS + CP'),
        Line2D([0], [0], color='blue', linestyle='-', linewidth=1.7, label=r'SOS ($n$ states)'),
        Line2D([0], [0], color='black', linestyle='-', linewidth=1.4, label='Experiment'),
    ]
    fig.legend(
        handles=legend_handles,
        loc='lower center',
        bbox_to_anchor=(0.50, 0.985),
        ncol=3,
        frameon=False,
        fontsize=10,
        handlelength=2.0,
        columnspacing=1.8
    )

    fig.subplots_adjust(left=0.12, right=0.88, top=0.95, bottom=0.07, hspace=0, wspace=0)

    # Render once so aligned Y-label positions are finalized, then place element labels directly above them
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for row_idx, item in enumerate(elements_data):
        ax_calc = axes[row_idx, 0]
        lbl_bbox = ax_calc.yaxis.label.get_window_extent(renderer=renderer)
        x_center_disp = 0.5 * (lbl_bbox.x0 + lbl_bbox.x1)
        x_axes, _ = ax_calc.transAxes.inverted().transform((x_center_disp, 0))
        ax_calc.text(
            x_axes, 0.88, f"{item['element']}",
            transform=ax_calc.transAxes, fontsize=10.5, fontweight='bold',
            va='top', ha='center'
        )

    plt.savefig(output_filename, format='svg', bbox_inches='tight')
    print(f"Successfully generated plot: {output_filename}")
    plt.close(fig)


def main():
    if len(sys.argv) != 2:
        print("Usage: python plot5x2spectra.py <input_file.txt>")
        sys.exit(1)

    input_file = sys.argv[1]
    elements_data = parse_input_file(input_file)

    ram_output = "RAM_FFR_noFFR_varied_w.svg"
    roa_output = "ROA_FFR_noFFR_varied_w.svg"

    plot_5x2_grid(elements_data, is_roa=False, output_filename=ram_output, xmin=0, xmax=1800, scale_xmin=300, scale_xmax=1800)
    plot_5x2_grid(elements_data, is_roa=True, output_filename=roa_output, xmin=0, xmax=1800, scale_xmin=300, scale_xmax=1800)


if __name__ == '__main__':
    main()