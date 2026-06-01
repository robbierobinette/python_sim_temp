#!/bin/bash
odir="out"
mkdir -p $odir

. .venv/bin/activate

radius=6

for hc in color gray ; do
	if [[ $hc == color ]] ; then
		hgrayflag=
		hgray=
	else
		hgrayflag=--grayscale
		hgray=-gray
	fi

	python ideology_histogram.py $hgrayflag --gray-black 0.75 --xlabel 'Distribution of Member Ideology'    --radius $radius --title "Current Congressional Ideology" --nominate --output $odir/current-ideology$hgray.png $odir/results-current.json > $odir/current-hist$hgray.out 2>&1 &
	python ideology_histogram.py $hgrayflag --xlabel 'Distribution of Member Ideology (Population Sigma)' --radius $radius --title "Simulated Congressional Ideology With Closed Primaries" --output $odir/primary-ideology$hgray.png $odir/results-primary.json > $odir/primary-hist$hgray.out 2>&1&
	python ideology_histogram.py $hgrayflag --xlabel 'Distribution of Member Ideology (Population Sigma)' --radius $radius --title "Simulated Congressional Ideology Under Current Rules" --output $odir/custom-ideology$hgray.png $odir/results-custom.json > $odir/custom-hist$hgray.out 2>&1&
	python ideology_histogram.py $hgrayflag --title-font-size=18 --xlabel 'Distribution of Member Ideology (Population Sigma)' --radius $radius --title "Congressional Ideology With Top-2" --output $odir/top-2-ideology$hgray.png $odir/results-top-2.json > $odir/top-2-hist$hgray.out 2>&1&
	python ideology_histogram.py $hgrayflag --title-font-size=18 --xlabel 'Distribution of Member Ideology (Population Sigma)' --radius $radius --title "Congressional Ideology With Top-5 Instant Runoff" --output $odir/irv-ideology$hgray.png $odir/results-irv.json > $odir/irv-hist$hgray.out 2>&1&
	python ideology_histogram.py $hgrayflag --xlabel 'Distribution of Member Ideology (Population Sigma)' --radius $radius --title "Simulated Congressional Ideology With Consensus Voting" --output $odir/condorcet-ideology$hgray.png $odir/results-condorcet.json > $odir/condorcet-hist$hgray.out 2>&1&

	python ideology_histogram.py $hgrayflag --radius 3 --combined-normals --min -5 --max 5 --title "Combined Voters by Ideology"   --xlabel="Left-Right Partisanship" --output $odir/combined-voters$hgray.png > $odir/combined-voters$hgray.out 2>&1 &
	python ideology_histogram.py $hgrayflag --radius 3 --stacked-normals  --min -5 --max 5 --title "Voters by Ideology"            --xlabel="Left-Right Partisanship" --output $odir/stacked-voters$hgray.png  > $odir/stacked-voters$hgray.out 2>&1 &
done





for c in color gray ; do 
	if [[ $c == color ]] ; then
		grayflag=
		gray=
	else 
		grayflag=--grayscale
		gray=-gray
	fi

	python draw_us_map.py --font-size=30 --results=out/results-primary.json   --colorization=representation $grayflag --output $odir/primary-map$gray.png --title "Simulated Representation with Closed Primaries" > out/primary-map$gray.out 2>&1 &
	python draw_us_map.py --font-size=40 --results=out/results-irv.json       --colorization=representation $grayflag --output $odir/irv-map$gray.png --title "Representation with Top-5 Instant Runoff" > out/irv-map$gray.out 2>&1 &
	python draw_us_map.py --font-size=30 --results=out/results-condorcet.json --colorization=representation $grayflag --output $odir/condorcet-map$gray.png --title "Simulated Representation with Consensus Voting" > out/condorcet-map$gray.out 2>&1 &
	python draw_us_map.py --font-size=30 --results=out/results-custom.json    --colorization=representation $grayflag --output $odir/custom-map$gray.png --title "Simulated Representation with the Current Rules" > out/custom-map$gray.out 2>&1 &
	python draw_us_map.py --font-size=40 --results=out/results-top-2.json     --colorization=representation $grayflag --output $odir/top-2-map$gray.png --title "Representation with Top-2" > out/top-2-map$gray.out 2>&1 &

done


python ideology_histogram.py --title-font-size 30 --radius 12 --partisan-lean --min=-60 --max=60 --output $odir/partisan-lean-histogram.png --title "District Partisan Lean"
python ideology_histogram.py --title-font-size 30 --radius 12 --grayscale --gray-black 60 --partisan-lean --min=-60 --max=60 --output $odir/partisan-lean-histogram-gray.png --title "District Partisan Lean"

wait;
open out/*.png
