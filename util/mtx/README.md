# mtx: mockturtle random-walk optimizer

`mtx.cpp` optimizes an XAG (B2, `xag` mode) or an AIG (U2, `aig` mode) with
[mockturtle](https://github.com/lsils/mockturtle): each step perturbs the
circuit (LUT remapping with K = 3..6 and exact/SOP resynthesis, zero-gain
rewriting, balancing) and then compresses it (exact 4-cut rewriting with the
complete XAG/AIG NPN database, windowed resubstitution, simulation-guided
resubstitution).  The walk accepts circuits up to ~3 gates above the best one.
The final circuit is checked against the input with a SAT miter.

Build (about a minute):

    git clone --depth 1 https://github.com/lsils/mockturtle.git ~/github/mockturtle
    cp util/mtx/mtx.cpp ~/github/mockturtle/examples/
    cd ~/github/mockturtle && mkdir build && cd build
    cmake .. -DCMAKE_BUILD_TYPE=Release -DMOCKTURTLE_EXAMPLES=ON && make mtx

Use through `util/tools.py` (`tools.mockturtle`, binary path in `$MTX`) or
`util/optimize.py --mt T` (also starts B2 runs from the stored U2 circuit),
`--mt-eslim T` (mockturtle perturbation followed by eSLIM).
