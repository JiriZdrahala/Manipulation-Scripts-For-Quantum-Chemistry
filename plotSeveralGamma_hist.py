import os
import sys
import matplotlib.pyplot as plt
import numpy as np

# --- Step 1: Parse Command-Line Arguments ---
files = sys.argv[1:]
if len(files) < 2:
    print("Usage: python plotSeveralGamma_hist_2.py <ROA_file> <RAM_file>")
    sys.exit(1)

roa_file = None
ram_file = None

for filepath in files:
    upper_name = os.path.basename(filepath).upper()
    if "ROA" in upper_name:
        roa_file = filepath
    elif "RAM" in upper_name:
        ram_file = filepath

if not roa_file or not ram_file:
    print("Error: Please provide one file with 'ROA' and one file with 'RAM' in the filename.")
    sys.exit(1)

# --- Step 2: Read Data from Files ---
def load_similarity_data(filename):
    try:
        # X (1st column) = Gamma, Y (3rd column) = Similarity Index
        data = np.loadtxt(filename)
        x_gamma = data[:, 0]
        y_sigma = data[:, 2].astype(float)
        print(f"Successfully read data from {filename}")
        return x_gamma, y_sigma
    except FileNotFoundError:
        print(f"Error: File {filename} not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading {filename}: {e}")
        sys.exit(1)

x_roa, y_roa = load_similarity_data(roa_file)
x_ram, y_ram = load_similarity_data(ram_file)

# --- Step 3: Create Flush Stacked Subplots (Top = ROA, Bottom = Raman) ---
fig, (ax_roa, ax_ram) = plt.subplots(
    2, 1, figsize=(6, 7.5), dpi=300, sharex=True,
    gridspec_kw={'hspace': 0}
)
fig.patch.set_facecolor('white')

panels = [
    (ax_roa, x_roa, y_roa, r'$s_{\mathrm{ROA}}$'),
    (ax_ram, x_ram, y_ram, r'$s_{\mathrm{RAM}}$'),
]

x_ticks = [0, 400, 800, 1200, 1600, 2000]
y_ticks = [0.2, 0.4, 0.6, 0.8, 1]

for ax, x_data, y_data, y_label in panels:
    ax.set_facecolor('white')

    # Solid connecting line beneath darkblue scatter markers
    ax.plot(x_data, y_data, color='darkblue', linestyle='-', linewidth=2.5, zorder=2)
    ax.scatter(x_data, y_data, color='darkblue', s=90, zorder=3)

    # Unrotated y-axis label
    ax.set_ylabel(y_label, fontsize=18, rotation=0, labelpad=16, va='center',fontstyle='italic')

    # Ticks and limits (padded upper y-limit so '1' does not collide with shared border)
    ax.set_xlim(0, 2100)
    ax.set_ylim(0, 1.06)

    ax.set_xticks(x_ticks)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(tick) for tick in y_ticks], fontsize=16)

    ax.tick_params(
        axis='both', which='major', direction='in', colors='black',
        length=6, width=2.0, top=True, right=True, labelsize=16
    )
    ax.tick_params(
        axis='both', which='minor', direction='in', colors='black',
        length=3, width=1.5, top=True, right=True
    )

    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_linewidth(2.0)
        spine.set_color('black')

# --- Step 4: Bottom X-Axis Labels and Alignment ---
ax_ram.set_xticklabels([str(tick) for tick in x_ticks], fontsize=16)
ax_ram.set_xlabel(r'$\Gamma\ /\ \text{cm}^{-1}$', fontsize=18)

fig.align_ylabels([ax_roa, ax_ram])
fig.subplots_adjust(hspace=0)

# --- Step 5: Save Plot ---
output_image = "gamma_scatter_line.png"
plt.savefig(output_image, dpi=300, format="png", bbox_inches='tight')
print(f"Successfully generated plot: {output_image}")
plt.close()