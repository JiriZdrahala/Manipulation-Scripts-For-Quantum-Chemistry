import matplotlib.pyplot as plt
import numpy as np
import sys

# --- Step 1: Data File Argument ---
data_filename = sys.argv[1]

# --- Step 2: Read Data from the File ---
try:
    # X (1st column) = Gamma, Y (3rd column) = Similarity Index
    data = np.loadtxt(data_filename)
    x_gamma = data[:, 0]
    y_sigma = data[:, 2]
    print(f"Successfully read data from {data_filename}")
except FileNotFoundError:
    print(f"Error: File {data_filename} not found.")
    exit()
except Exception as e:
    print(f"Error reading file: {e}")
    exit()

# --- Step 3: Create the Plot ---
fig, ax = plt.subplots(figsize=(6, 4.5), dpi=100)

# Set the background to white
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

# --- Plot Line and Scatter Dots ---
y_sigma = [float(i) for i in y_sigma]

# Direct solid connecting line placed beneath markers
ax.plot(x_gamma, y_sigma, color='darkblue', linestyle='-', linewidth=2.5, zorder=2)

# Scatter markers placed on top
ax.scatter(x_gamma, y_sigma, color='darkblue', s=90, zorder=3)

# --- Axis Labels ---
x_label = r'$\Gamma\ /\ \text{cm}^{-1}$'
y_label = r's'
ax.set_xlabel(x_label, fontsize=18)
ax.set_ylabel(y_label, fontsize=16,fontstyle='italic')

# --- Define Ticks Explicitly ---
x_ticks = [0, 400, 800, 1200, 1600, 2000]
ax.set_xticks(x_ticks)
ax.set_xticklabels([str(tick) for tick in x_ticks], fontsize=14)

y_ticks = [0.2, 0.4, 0.6, 0.8, 1]
ax.set_yticks(y_ticks)
ax.set_yticklabels([str(tick) for tick in y_ticks], fontsize=14)

ax.tick_params(axis='both', which='major', direction='in', length=6, width=2.0,
                top=True, right=True, labelsize=14)
ax.tick_params(axis='both', which='minor', direction='in', length=3, width=1.5,
                top=True, right=True)

# --- Set Axis Limits ---
ax.set_xlim(0, 2100)
ax.set_ylim(0, 1)

# --- Remove Grid and Fine-tune ---
ax.grid(False)

# Make the axes lines and ticks black
ax.spines['top'].set_color('black')
ax.spines['right'].set_color('black')
ax.spines['left'].set_color('black')
ax.spines['bottom'].set_color('black')
ax.tick_params(axis='both', colors='black', width=1, labelsize=16)
for spine in ax.spines.values():
    spine.set_linewidth(2.0)
    spine.set_color('black')


# Ensure elements don't get cut off
plt.tight_layout()

# --- Save Plot ---
output_image = "gamma_scatter_line.png"
plt.savefig(output_image, dpi=300, format="png")
print(f"Successfully generated plot: {output_image}")
plt.close()