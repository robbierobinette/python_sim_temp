#!/usr/bin/env python3
"""
Generate ideology histogram from results-actual.json file.

This script creates a histogram visualization where each winner is represented
as a circle, and the circles are stacked to form a histogram. The visualization
is based on the TypeScript/D3 code in tscode/HistogramLayout.ts but simplified
for static output using matplotlib.

Usage:
    python ideology_histogram.py

Output:
    ideology_histogram.png - Histogram showing ideology distribution of winners
"""

import json
import csv
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
from typing import List, Optional, Tuple
from dataclasses import dataclass
import argparse
import sys


# Default x-axis tick labels for ideology histograms, left (liberal) to right
# (conservative). Mapped onto 5 evenly spaced positions across [--min, --max].
IDEOLOGY_WORD_LABELS = [
    'Extremely Liberal',
    'Liberal',
    'Balanced',
    'Conservative',
    'Extremely Conservative',
]


@dataclass
class DataPoint:
    """Represents a data point with value and optional metadata."""
    value: float
    label: str = ""
    color: str = "#1f77b4"


class IdeologyHistogram:
    """Creates histogram visualization of winner ideologies."""
    
    def __init__(self, 
                 width: int = 1000,
                 height: int = 600,
                 radius: float = 2.0,
                 domain_min: float = None,
                 domain_max: float = None,
                 gradient_min: float = -1.0,
                 gradient_max: float = 1.0,
                 title: str = "Histogram",
                 title_font_size: int = 14,
                 circle_outline: bool = True,
                 circle_outline_color: str = None,
                 grayscale: bool = False,
                 gray_black_magnitude: float = 1.5):
        """
        Initialize the histogram parameters.
        
        Args:
            width: Canvas width in pixels
            height: Canvas height in pixels  
            radius: Radius of circles representing winners
            domain_min: Minimum value (if None, will be calculated from data)
            domain_max: Maximum value (if None, will be calculated from data)
            gradient_min: Minimum value for blue in gradient (default: -1.5)
            gradient_max: Maximum value for red in gradient (default: 1.5)
            title: Title for the histogram (default: "Histogram")
            title_font_size: Font size for the title (default: 14)
            circle_outline: If True, draw a stroke around each circle
            grayscale: If True, color circles by |value| from white (center) to black (+/- gray_black_magnitude)
            gray_black_magnitude: Magnitude at which grayscale reaches full black (default: 1.5)
        """
        self.width = width
        self.height = height
        self.radius = radius
        self.circle_outline = circle_outline
        self.circle_outline_color = circle_outline_color
        self.grayscale = grayscale
        self.gray_black_magnitude = gray_black_magnitude
        self.domain_min = domain_min
        self.domain_max = domain_max
        self.range = self.domain_max - self.domain_min
        self.gradient_min = gradient_min
        self.gradient_max = gradient_max
        self.title = title
        self.title_font_size = title_font_size
        
        # Calculate layout parameters similar to TypeScript code
        self.diameter = 2 * self.radius
        self.spacing = self.diameter - 1
        self.n_buckets = int(self.width / self.spacing)
        
        # Y position where histogram bars start (from bottom)
        self.y_floor = self.height - 50  # Leave space for axis labels
        
        # Create color map for ideology gradient (blue to purple to red)
        self.color_map = mcolors.LinearSegmentedColormap.from_list(
            'ideology', ['#0000ff', '#8000ff', '#ff0000']
        )

        # Grayscale map fades from white (center) to black (extremes).
        self.gray_color_map = mcolors.LinearSegmentedColormap.from_list(
            'ideology_grayscale', ['#ffffff', '#000000']
        )

    def value_to_color(self, value: float) -> str:
        """Convert an ideology value to a color using the gradient."""
        if self.grayscale:
            # Color by magnitude: white at center, black at +/- gray_black_magnitude.
            # A Democrat at -2 and a Republican at +2 are both black.
            normalized = abs(value) / self.gray_black_magnitude
            normalized = max(0.0, min(1.0, normalized))
            return mcolors.rgb2hex(self.gray_color_map(normalized))

        # Normalize value to [0, 1] range based on gradient_min and gradient_max
        normalized = (value - self.gradient_min) / (self.gradient_max - self.gradient_min)
        normalized = max(0.0, min(1.0, normalized))  # Clamp to [0, 1]

        # Get RGB color from colormap
        rgb = self.color_map(normalized)

        # Convert to hex color
        return mcolors.rgb2hex(rgb)
    
    def create_data_points(self, values: List[float], labels: List[str] = None, colors: List[str] = None) -> List[DataPoint]:
        """Create DataPoint objects from a list of values."""
        if labels is None:
            labels = [""] * len(values)
        
        data_points = []
        for i, value in enumerate(values):
            # Use gradient color based on value if no colors provided
            if colors is None:
                color = self.value_to_color(value)
            else:
                color = colors[i] if i < len(colors) else self.value_to_color(value)
            
            data_point = DataPoint(
                value=value,
                label=labels[i] if i < len(labels) else "",
                color=color
            )
            data_points.append(data_point)
        
        return data_points
    
    def bucket_index(self, value: float) -> int:
        return int((value - self.domain_min) / self.range * self.n_buckets)
        
    def calculate_circle_positions(self, data_points: List[DataPoint]) -> Tuple[List[Tuple[float, float, DataPoint]], List[int]]:
        """
        Calculate x,y positions for all circles in the histogram.
        
        Returns:
            Tuple of (circle_positions, bucket_counts)
        """
        # Group data points by bucket
        bucket_data_points = [[] for _ in range(self.n_buckets)]
        
        for data_point in data_points:
            index = self.bucket_index(data_point.value)
            if 0 <= index < self.n_buckets:
                bucket_data_points[index].append(data_point)
        
        # Calculate bucket counts
        bucket_counts = [len(bucket) for bucket in bucket_data_points]
        
        circle_positions = []
        
        # Process each bucket separately
        for bucket_index in range(self.n_buckets):
            if not bucket_data_points[bucket_index]:
                continue
                
            # Calculate bucket center - all circles in this bucket will be centered
            x = bucket_index * self.spacing + self.spacing / 2
            
            # Position circles within this bucket - all centered at bucket_center
            for i, data_point in enumerate(bucket_data_points[bucket_index]):
                # Calculate y position (stack circles from bottom up)
                y = 25 + (i * self.spacing + self.radius)
                
                circle_positions.append((x, y, data_point))
        
        return circle_positions, bucket_counts
    
    def _panel_height_from_counts(self, bucket_counts: List[int]) -> float:
        max_bucket_height = max(bucket_counts, default=0) * self.spacing
        padding = 100  # Space for title and labels
        min_height = 400
        return max(max_bucket_height + padding, min_height)

    def _tick_positions(
        self,
        x_labels: List[str],
        x_label_values: Optional[List[float]],
    ) -> List[float]:
        if x_label_values is not None:
            return [
                (val - self.domain_min) / self.range * self.width
                for val in x_label_values
            ]
        return np.linspace(0, self.width, len(x_labels)).tolist()

    def draw_panel_on_axes(
        self,
        ax,
        circle_positions: List[Tuple[float, float, DataPoint]],
        max_height: float,
        x_labels: Optional[List[str]],
        x_label_values: Optional[List[float]],
        xlabel: str,
        panel_title: str,
        show_x_axis: bool,
    ) -> None:
        """Draw one circle histogram panel on an existing axes (shared domain in self)."""
        if x_labels is None:
            x_labels = [''] * self.n_buckets

        ax.set_xlim(0, self.width)
        ax.set_ylim(0, max_height)
        ax.set_aspect('equal', adjustable='box')

        if self.circle_outline:
            if self.circle_outline_color is not None:
                outline_color = self.circle_outline_color
            else:
                # White strokes vanish on the white center circles in grayscale mode,
                # so use a mid-gray outline that stays visible across the whole range.
                outline_color = '#808080' if self.grayscale else 'white'
            edge_kw = dict(edgecolor=outline_color, linewidth=0.5)
        else:
            edge_kw = dict(edgecolor='none', linewidth=0)
        for x, y, data_point in circle_positions:
            circle = patches.Circle(
                (x, y),
                self.radius,
                facecolor=data_point.color,
                alpha=0.8,
                **edge_kw,
            )
            ax.add_patch(circle)

        label_positions = self._tick_positions(x_labels, x_label_values)
        if show_x_axis:
            ax.set_xticks(label_positions)
            ax.set_xticklabels(x_labels)
            ax.set_xlabel(xlabel, fontsize=12)
            ax.set_ylabel('Count', fontsize=12)
        else:
            ax.set_xticks([])
            ax.set_xticklabels([])
            ax.set_ylabel('')

        ax.set_yticks([])
        ax.set_title(panel_title, fontsize=self.title_font_size, fontweight='bold')
        ax.set_ylim(0, max_height)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.3, axis='y')

    def create_histogram(self, data_points: List[DataPoint], x_labels: List[str] = None, x_label_values: List[float] = None, output_filename: str = None, display: bool = False, xlabel: str = 'Values'):
        """Create and save the histogram visualization."""
        circle_positions, bucket_counts = self.calculate_circle_positions(data_points)
        max_height = self._panel_height_from_counts(bucket_counts)

        fig, ax = plt.subplots(figsize=(self.width/100, max_height/100), dpi=100)
        self.draw_panel_on_axes(
            ax,
            circle_positions,
            max_height,
            x_labels,
            x_label_values,
            xlabel,
            self.title,
            show_x_axis=True,
        )

        plt.tight_layout()

        if output_filename:
            plt.savefig(output_filename, dpi=300, bbox_inches='tight')

        if display:
            plt.show()
        else:
            plt.close()


def load_ideology_data(filename: str, use_nominate: bool = False) -> Tuple[List[float], List[str]]:
    """Load ideology data from JSON file and return values and labels.
    
    Args:
        filename: Path to JSON file with district results
        use_nominate: If True, use nominate_dim1 values; if False, use winner_ideology
    
    Returns:
        Tuple of (values, party_labels)
    """
    with open(filename, 'r') as f:
        data = json.load(f)
    
    values = []
    party = []
    
    for district_result in data['district_results']:
        if use_nominate:
            # Use nominate_dim1 if available, otherwise skip
            if 'nominate_dim1' in district_result:
                values.append(district_result['nominate_dim1'])
                party.append(district_result['winner_party'])
        else:
            values.append(district_result['winner_ideology'])
            party.append(district_result['winner_party'])
    
    return values, party


def parse_partisan_lean(pvi_string: str) -> float:
    """Parse Cook PVI string to numeric value.
    
    Converts:
        R+NN -> NN (positive)
        D+NN -> -NN (negative)
        EVEN -> 0
    
    Args:
        pvi_string: String like "R+27", "D+5", or "EVEN"
    
    Returns:
        Numeric value representing partisan lean
    """
    pvi_string = pvi_string.strip()
    
    if pvi_string == "EVEN":
        return 0.0
    
    if pvi_string.startswith("R+"):
        return float(pvi_string[2:])
    elif pvi_string.startswith("D+"):
        return -float(pvi_string[2:])
    else:
        # Handle edge cases
        print(f"Warning: Unknown PVI format: {pvi_string}, treating as 0")
        return 0.0


def load_partisan_lean_data(filename: str) -> Tuple[List[float], List[str]]:
    """Load partisan lean data from Cook Political Data CSV file.
    
    Args:
        filename: Path to CSV file with Cook Political Data
    
    Returns:
        Tuple of (values, party_labels)
    """
    values = []
    party = []
    
    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header row
        
        for row in reader:
            if len(row) >= 5:  # Ensure we have enough columns
                # Column 3 is party (0-based: State, Number, Member, Party, 2025 Cook PVI)
                # Column 4 is the Cook PVI
                party_label = row[3].strip()
                pvi_string = row[4].strip()
                
                # Parse the PVI string to numeric value
                lean_value = parse_partisan_lean(pvi_string)
                
                values.append(lean_value)
                party.append(party_label)
    
    return values, party


def _map_hsall_party_code(party_code: str) -> str:
    """Map HSall party_code to short labels (same as generate_current_results)."""
    party_map = {
        '100': 'Dem',
        '200': 'Rep',
        '328': 'Ind',
        '329': 'Ind',
    }
    return party_map.get(party_code, 'Other')


def load_hsall_nominate(
    filename: str,
    congress: str,
    exclude_territory_delegates: bool = True,
) -> Tuple[List[float], List[str]]:
    """Load NOMINATE dim1 from HSall_members.csv for one House Congress.

    Args:
        filename: Path to HSall_members.csv
        congress: Congress number as string (e.g. '113' for the Congress in session during 2014)
        exclude_territory_delegates: If True, drop AS, GU, MP, VI, DC (non-voting), matching generate_current_results

    Returns:
        Tuple of (nominate_dim1 values, party labels)
    """
    territory_delegates = frozenset(['AS', 'GU', 'MP', 'VI', 'DC'])
    values: List[float] = []
    party: List[str] = []

    with open(filename, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get('congress') != congress or row.get('chamber') != 'House':
                continue
            if not row.get('nominate_dim1'):
                continue
            state = row.get('state_abbrev', '')
            if exclude_territory_delegates and state in territory_delegates:
                continue
            values.append(float(row['nominate_dim1']))
            party.append(_map_hsall_party_code(row.get('party_code', '')))

    return values, party


def parse_custom_xtick_labels(args) -> Optional[Tuple[List[str], List[float]]]:
    """If ``--xtick-labels`` or ``--labels`` is set, return tick labels and domain positions."""
    spec = (getattr(args, 'xtick_labels', '') or getattr(args, 'labels', '') or '').strip()
    if not spec:
        return None
    # Split on commas; consecutive commas yield empty strings (blank tick labels).
    labels = [s.strip() for s in spec.split(',')]
    values = np.linspace(args.min, args.max, len(labels)).tolist()
    return labels, values


def main():
    """Main function to generate the ideology histogram."""
    # Set up command line argument parsing
    parser = argparse.ArgumentParser(description='Generate ideology histogram from JSON file or partisan lean CSV')
    parser.add_argument('json_file', nargs='?', default='results-actual.json',
                       help='JSON file containing ideology data (default: results-actual.json)')
    parser.add_argument('-o', '--output', default=None,
                       help='Output filename for the histogram (if not specified, no file is saved)')
    parser.add_argument('--display', action='store_true',
                       help='Display the histogram on screen')
    parser.add_argument('--radius', type=float, default=6.0,
                       help='Radius of circles in pixels (default: 6.0)')
    parser.add_argument('--no-circle-outline', action='store_true',
                       help='Do not draw a stroke around each circle')
    parser.add_argument('--circle-outline-color', type=str, default=None,
                       help='Color for the circle outline stroke (default: white, or gray in --grayscale mode)')
    parser.add_argument('--grayscale', action='store_true',
                       help='Color circles by |value|: white at center fading to black at +/- --gray-black (Dem at -1.5 and Rep at +1.5 are both black)')
    parser.add_argument('--gray-black', type=float, default=1.5,
                       help='Magnitude at which grayscale reaches full black (default: 1.5)')
    parser.add_argument('--min', type=float, default=-2.5,
                       help='Minimum domain value (default: -2.5)')
    parser.add_argument('--max', type=float, default=2.5,
                       help='Maximum domain value (default: 2.5)')
    parser.add_argument('--title', type=str, default='Histogram',
                       help='Title for the histogram (default: "Histogram")')
    parser.add_argument('--xlabel', type=str, default='Member Partisanship',
                       help='Label for the x-axis (default: "Member Partisanship")')
    parser.add_argument('--xtick-labels', type=str, default='',
                       help='Comma-separated x-axis tick labels (overrides defaults; positions evenly spaced in [--min, --max]; use consecutive commas for an empty label, e.g. a,,b)')
    parser.add_argument('--labels', type=str, default='',
                       help='Alias for --xtick-labels (comma-separated)')
    parser.add_argument('--nominate', action='store_true',
                       help='Use nominate_dim1 values instead of winner_ideology (typically ranges from -1 to 1)')
    parser.add_argument('--partisan-lean', action='store_true',
                       help='Use partisan lean data from CookPoliticalData.csv (ranges from -50 to 50)')
    parser.add_argument('--hsall', action='store_true',
                       help='Load NOMINATE dim1 from HSall_members.csv (use with --congress)')
    parser.add_argument('--hsall-csv', type=str, default='HSall_members.csv',
                       help='Path to HSall_members.csv (default: HSall_members.csv)')
    parser.add_argument('--congress', type=str, default=None,
                       help='Congress number for --hsall (e.g. 113 for calendar year 2014)')
    parser.add_argument('--unit-normal', action='store_true',
                       help='Plot stratified quantiles of N(0,1) (use --samples; same circle layout as other modes)')
    parser.add_argument('--stacked-normals', action='store_true',
                       help='Three stacked stratified normal panels (shared --min/--max); distributions fixed; counts from --stacked-sizes')
    parser.add_argument('--combined-normals', action='store_true',
                       help='Single histogram combining the three stratified normals; Republicans layered at the bottom, then Democrats, then Independents on top (counts from --stacked-sizes)')
    parser.add_argument('--stacked-sizes', type=str, default='1000,2000,2000',
                       help='With --stacked-normals: comma-separated sample counts for top, middle, bottom (default: 1000,2000,2000)')
    parser.add_argument('--stacked-heights', type=str, default=None,
                       help='With --stacked-normals: optional three comma-separated positive numbers for row height ratios (default: from each panel data height)')
    parser.add_argument('--stacked-spacing', type=float, default=0.18,
                       help='With --stacked-normals: vertical gap between panels (GridSpec hspace; default: 0.18)')
    parser.add_argument('--samples', type=int, default=1000,
                       help='Number of stratified samples for --unit-normal (default: 1000)')
    parser.add_argument('--title-font-size', type=int, default=14,
                       help='Font size for the title (default: 14)')
    
    args = parser.parse_args()

    if args.hsall and args.congress is None:
        print("Error: --hsall requires --congress (e.g. --congress 113 for 2014).")
        sys.exit(1)
    if args.hsall and args.partisan_lean:
        print("Error: --hsall cannot be used with --partisan-lean.")
        sys.exit(1)
    if args.unit_normal and args.partisan_lean:
        print("Error: --unit-normal cannot be used with --partisan-lean.")
        sys.exit(1)
    if args.unit_normal and args.hsall:
        print("Error: --unit-normal cannot be used with --hsall.")
        sys.exit(1)
    if args.unit_normal and args.nominate:
        print("Error: --unit-normal cannot be used with --nominate.")
        sys.exit(1)
    if args.unit_normal and args.samples < 1:
        print("Error: --samples must be at least 1.")
        sys.exit(1)
    if (args.stacked_normals or args.combined_normals) and (
        args.unit_normal or args.hsall or args.partisan_lean or args.nominate
    ):
        print(
            "Error: --stacked-normals/--combined-normals cannot be used with "
            "--unit-normal, --hsall, --partisan-lean, or --nominate."
        )
        sys.exit(1)
    if args.stacked_normals and args.combined_normals:
        print("Error: --stacked-normals and --combined-normals are mutually exclusive.")
        sys.exit(1)

    unit_normal_values = None
    if args.unit_normal:
        from scipy.stats import norm
        from sampling_utils import stratified_quantile_samples

        unit_normal_values = stratified_quantile_samples(
            args.samples,
            norm(loc=0, scale=1),
            finite_last_quantile=True,
        )
        if args.min == -2.5 and args.max == 2.5:
            x_mag = float(max(-unit_normal_values.min(), unit_normal_values.max()))
            pad = 0.02 * x_mag if x_mag > 0 else 1.0
            args.min = -x_mag - pad
            args.max = x_mag + pad
        if args.title == 'Histogram':
            args.title = f'Standard normal — {args.samples} stratified quantiles'
        if args.xlabel == 'Member Partisanship':
            args.xlabel = 'z (standard units)'
    
    # Adjust defaults for partisan-lean mode
    if args.partisan_lean:
        # If min/max are at defaults, adjust them for partisan lean range (-50 to +50)
        if args.min == -2.5 and args.max == 2.5:
            args.min = -50.0
            args.max = 50.0
        # Update xlabel default if not explicitly set
        if args.xlabel == 'Member Partisanship':
            args.xlabel = 'District Partisan Lean'
    
    # Adjust defaults for nominate mode (and HSall, which uses raw dim1)
    if not args.unit_normal and not args.stacked_normals and not args.combined_normals and (args.nominate or args.hsall):
        # If min/max are at defaults, adjust them for nominate range
        if args.min == -2.5 and args.max == 2.5:
            args.min = -1.0
            args.max = 1.0
    
    gradient_min = -1.5
    gradient_max = 1.5
    if args.stacked_normals or args.combined_normals:
        gradient_min = args.min
        gradient_max = args.max
    elif args.unit_normal:
        gradient_min = args.min
        gradient_max = args.max
    elif args.nominate or args.hsall:
        gradient_min = -0.5
        gradient_max = 0.5
    elif args.partisan_lean:
        # For partisan lean, use appropriate gradient range
        gradient_min = -25.0
        gradient_max = 25.0

    # Create histogram generator with custom domain and radius
    histogram = IdeologyHistogram(radius=args.radius, 
                    domain_min=args.min, 
                    domain_max=args.max, 
                    gradient_min=gradient_min,
                    gradient_max=gradient_max,
                    title=args.title,
                    title_font_size=args.title_font_size,
                    circle_outline=not args.no_circle_outline,
                    circle_outline_color=args.circle_outline_color,
                    grayscale=args.grayscale,
                    gray_black_magnitude=args.gray_black)
    
    try:
        if args.stacked_normals:
            from scipy.stats import norm
            from sampling_utils import stratified_quantile_samples

            try:
                size_parts = [p.strip() for p in args.stacked_sizes.split(',')]
                if len(size_parts) != 3:
                    raise ValueError('need exactly three values')
                n_top, n_mid, n_bot = (int(p) for p in size_parts)
            except ValueError:
                print(
                    "Error: --stacked-sizes must be three comma-separated integers "
                    "(e.g. 1000,2000,2000)."
                )
                sys.exit(1)
            if min(n_top, n_mid, n_bot) < 1:
                print("Error: each --stacked-sizes value must be at least 1.")
                sys.exit(1)

            # color per panel: independents (centered), Democrats (left), Republicans (right).
            # In grayscale mode: Republicans black, Democrats white, Independents gray.
            rows_spec = [
                (n_top, 0.0, 1.5, '#808080' if args.grayscale else '#8000ff', 'Independents'),
                (n_mid, -1.0, 1.0, '#ffffff' if args.grayscale else '#0000ff', 'Democrats'),
                (n_bot, 1.0, 1.0, '#000000' if args.grayscale else '#ff0000', 'Republicans'),
            ]
            custom_ticks = parse_custom_xtick_labels(args)
            if custom_ticks:
                ideology_labels, ideology_values = custom_ticks
            else:
                ideology_labels = IDEOLOGY_WORD_LABELS
                ideology_values = np.linspace(
                    args.min, args.max, len(IDEOLOGY_WORD_LABELS)
                ).tolist()

            panels = []
            for n_samp, mu, sigma, panel_color, subtitle in rows_spec:
                vals = stratified_quantile_samples(
                    n_samp,
                    norm(loc=mu, scale=sigma),
                    finite_last_quantile=True,
                )
                dp = histogram.create_data_points(
                    vals, [''] * len(vals), [panel_color] * len(vals)
                )
                pos, counts = histogram.calculate_circle_positions(dp)
                # Compact y-range: hug the top of the tallest stack, leaving just
                # enough margin to clear the topmost circle (bars start at y=25).
                tallest = max(counts, default=0)
                top_edge = 25 + max(tallest - 1, 0) * histogram.spacing + histogram.diameter
                max_h = top_edge + histogram.radius
                panels.append((pos, max_h, subtitle))

            data_heights = [p[1] for p in panels]
            if args.stacked_heights:
                try:
                    h_parts = [p.strip() for p in args.stacked_heights.split(',')]
                    if len(h_parts) != 3:
                        raise ValueError('need exactly three values')
                    height_ratios = [float(p) for p in h_parts]
                except ValueError:
                    print(
                        "Error: --stacked-heights must be three comma-separated numbers "
                        "(e.g. 1,1,1 or 2,3,1)."
                    )
                    sys.exit(1)
                if min(height_ratios) <= 0:
                    print("Error: each --stacked-heights value must be positive.")
                    sys.exit(1)
            else:
                height_ratios = data_heights

            if args.stacked_spacing < 0:
                print("Error: --stacked-spacing must be non-negative.")
                sys.exit(1)

            fig = plt.figure(
                figsize=(histogram.width / 100, sum(data_heights) / 100 * 1.08),
                dpi=100,
            )
            gs = GridSpec(
                3,
                1,
                figure=fig,
                height_ratios=height_ratios,
                hspace=args.stacked_spacing,
            )
            for i, (pos, max_h, subtitle) in enumerate(panels):
                ax = fig.add_subplot(gs[i, 0])
                histogram.draw_panel_on_axes(
                    ax,
                    pos,
                    max_h,
                    ideology_labels,
                    ideology_values,
                    args.xlabel,
                    subtitle,
                    show_x_axis=(i == len(panels) - 1),
                )
            # Panels are self-labeled (Independents/Democrats/Republicans), so the
            # stacked-normals figure intentionally has no overall title.
            out_path = args.output or 'stacked_normals.png'
            plt.savefig(out_path, dpi=300, bbox_inches='tight')
            if args.display:
                plt.show()
            else:
                plt.close()
            return

        if args.combined_normals:
            from scipy.stats import norm
            from sampling_utils import stratified_quantile_samples

            try:
                size_parts = [p.strip() for p in args.stacked_sizes.split(',')]
                if len(size_parts) != 3:
                    raise ValueError('need exactly three values')
                n_top, n_mid, n_bot = (int(p) for p in size_parts)
            except ValueError:
                print(
                    "Error: --stacked-sizes must be three comma-separated integers "
                    "(e.g. 1000,2000,2000)."
                )
                sys.exit(1)
            if min(n_top, n_mid, n_bot) < 1:
                print("Error: each --stacked-sizes value must be at least 1.")
                sys.exit(1)

            # In grayscale mode: Republicans black, Democrats white, Independents gray.
            # Draw order = stacking order (bottom first): Republicans, then Democrats,
            # then Independents on top. --stacked-sizes maps to (Independents, Democrats,
            # Republicans), matching the stacked-normals panel order.
            groups_spec = [
                (n_bot, 1.0, 1.0, '#000000' if args.grayscale else '#ff0000'),   # Republicans
                (n_mid, -1.0, 1.0, '#ffffff' if args.grayscale else '#0000ff'),  # Democrats
                (n_top, 0.0, 1.5, '#808080' if args.grayscale else '#8000ff'),   # Independents
            ]

            custom_ticks = parse_custom_xtick_labels(args)
            if custom_ticks:
                ideology_labels, ideology_values = custom_ticks
            else:
                ideology_labels = IDEOLOGY_WORD_LABELS
                ideology_values = np.linspace(
                    args.min, args.max, len(IDEOLOGY_WORD_LABELS)
                ).tolist()

            data_points = []
            for n_samp, mu, sigma, color in groups_spec:
                vals = stratified_quantile_samples(
                    n_samp,
                    norm(loc=mu, scale=sigma),
                    finite_last_quantile=True,
                )
                data_points.extend(
                    histogram.create_data_points(
                        vals, [''] * len(vals), [color] * len(vals)
                    )
                )

            pos, counts = histogram.calculate_circle_positions(data_points)
            # Compact y-range: hug the top of the tallest stack (bars start at y=25).
            tallest = max(counts, default=0)
            top_edge = 25 + max(tallest - 1, 0) * histogram.spacing + histogram.diameter
            max_h = top_edge + histogram.radius

            fig, ax = plt.subplots(
                figsize=(histogram.width / 100, max_h / 100), dpi=100
            )
            histogram.draw_panel_on_axes(
                ax,
                pos,
                max_h,
                ideology_labels,
                ideology_values,
                args.xlabel,
                args.title if args.title != 'Histogram' else '',
                show_x_axis=True,
            )
            plt.tight_layout()
            out_path = args.output or 'combined_normals.png'
            plt.savefig(out_path, dpi=300, bbox_inches='tight')
            if args.display:
                plt.show()
            else:
                plt.close()
            return

        # Load data from appropriate source
        if args.partisan_lean:
            # Load partisan lean data from CSV
            csv_file = 'CookPoliticalData.csv'
            values, party = load_partisan_lean_data(csv_file)
        elif args.unit_normal:
            values = unit_normal_values.tolist()
            party = [''] * len(values)
        elif args.hsall:
            values, party = load_hsall_nominate(args.hsall_csv, args.congress)
        else:
            # Load data from JSON file
            values, party = load_ideology_data(args.json_file, use_nominate=args.nominate)
        
        # Check if we have any data
        if len(values) == 0:
            if args.partisan_lean:
                print("Error: No partisan lean data found in CookPoliticalData.csv")
            elif args.unit_normal:
                print("Error: No unit-normal samples (unexpected).")
            elif args.hsall:
                print(f"Error: No House rows with NOMINATE dim1 found in {args.hsall_csv} for Congress {args.congress}.")
            elif args.nominate:
                print("Error: No nominate_dim1 values found in the JSON file.")
                print("The --nominate flag requires data with nominate_dim1 fields.")
                print("Try running without --nominate to use winner_ideology values instead.")
            else:
                print("Error: No winner_ideology values found in the JSON file.")
            sys.exit(1)
        
        # Create data points (colors will be generated from gradient)
        data_points = histogram.create_data_points(values, party)
        
        # Define ideology labels for x-axis
        custom_ticks = parse_custom_xtick_labels(args)
        if custom_ticks:
            ideology_labels, ideology_values = custom_ticks
        else:
            # Generate numeric labels based on mode
            if args.partisan_lean:
                # For partisan lean mode, use D+40 to R+40 range
                ideology_labels = ['D+40', 'D+20', 'EVEN', 'R+20', 'R+40']
                ideology_values = [-40.0, -20.0, 0.0, 20.0, 40.0]
            elif args.unit_normal:
                tick_vals = np.linspace(args.min, args.max, 5)
                ideology_values = tick_vals.tolist()
                ideology_labels = [f'{t:.1f}' for t in tick_vals]
            elif args.nominate or args.hsall:
                # Nominate ideology (-1 to 1 range): word labels left to right.
                ideology_labels = IDEOLOGY_WORD_LABELS
                ideology_values = [-1.0, -0.5, 0.0, 0.5, 1.0]
            else:
                # Winner_ideology mode (-2 to 2 range): word labels left to right.
                ideology_labels = IDEOLOGY_WORD_LABELS
                ideology_values = [-2.0, -1.0, 0.0, 1.0, 2.0]

        # Generate histogram
        histogram.create_histogram(data_points, ideology_labels, ideology_values, args.output, args.display, args.xlabel)
        
    except FileNotFoundError:
        if args.partisan_lean:
            print("Error: CookPoliticalData.csv not found.")
        elif args.unit_normal:
            print("Error: Missing dependency file (unexpected for --unit-normal).")
        elif args.hsall:
            print(f"Error: {args.hsall_csv} not found.")
        else:
            print(f"Error: {args.json_file} not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error generating histogram: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
