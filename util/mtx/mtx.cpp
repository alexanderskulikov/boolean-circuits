// XAG/AIG random-walk optimizer built on mockturtle (explorer-style).
// usage: mtx <xag|aig> in.txt out.txt timeout_sec seed
// format: "n g o" then g lines "A|X la lb" (AIGER literals, node i = n+1+k), then o output literals.
#include <mockturtle/networks/xag.hpp>
#include <mockturtle/networks/aig.hpp>
#include <mockturtle/networks/klut.hpp>
#include <mockturtle/algorithms/cleanup.hpp>
#include <mockturtle/algorithms/rewrite.hpp>
#include <mockturtle/algorithms/cut_rewriting.hpp>
#include <mockturtle/algorithms/node_resynthesis/xag_npn.hpp>
#include <mockturtle/algorithms/node_resynthesis/sop_factoring.hpp>
#include <mockturtle/algorithms/node_resynthesis.hpp>
#include <mockturtle/algorithms/xag_resub.hpp>
#include <mockturtle/algorithms/aig_resub.hpp>
#include <mockturtle/algorithms/sim_resub.hpp>
#include <mockturtle/algorithms/functional_reduction.hpp>
#include <mockturtle/algorithms/lut_mapper.hpp>
#include <mockturtle/algorithms/collapse_mapped.hpp>
#include <mockturtle/algorithms/xag_balancing.hpp>
#include <mockturtle/algorithms/aig_balancing.hpp>
#include <mockturtle/algorithms/refactoring.hpp>
#include <mockturtle/algorithms/equivalence_checking.hpp>
#include <mockturtle/algorithms/miter.hpp>
#include <mockturtle/views/depth_view.hpp>
#include <mockturtle/views/fanout_view.hpp>
#include <mockturtle/views/mapping_view.hpp>
#include <mockturtle/utils/tech_library.hpp>
#include <chrono>
#include <fstream>
#include <iostream>
#include <random>

using namespace mockturtle;

template<class Ntk>
Ntk read_txt( const char* path )
{
  std::ifstream in( path );
  uint32_t n, g, o;
  in >> n >> g >> o;
  Ntk ntk;
  std::vector<typename Ntk::signal> s( n + 1 + g );
  s[0] = ntk.get_constant( false );
  for ( uint32_t i = 1; i <= n; ++i )
    s[i] = ntk.create_pi();
  auto lit = [&]( uint32_t l ) { return s[l >> 1] ^ ( ( l & 1 ) != 0 ); };
  for ( uint32_t k = 0; k < g; ++k )
  {
    std::string t;
    uint32_t a, b;
    in >> t >> a >> b;
    if ( t == "A" )
      s[n + 1 + k] = ntk.create_and( lit( a ), lit( b ) );
    else
    {
      if constexpr ( std::is_same_v<Ntk, xag_network> )
        s[n + 1 + k] = ntk.create_xor( lit( a ), lit( b ) );
      else
        s[n + 1 + k] = ntk.create_xor( lit( a ), lit( b ) ); // aig: expands to 3 ANDs
    }
  }
  for ( uint32_t k = 0; k < o; ++k )
  {
    uint32_t l;
    in >> l;
    ntk.create_po( lit( l ) );
  }
  return ntk;
}

template<class Ntk>
void write_txt( Ntk const& ntk0, const char* path )
{
  Ntk ntk = cleanup_dangling( ntk0 );
  std::vector<uint32_t> idx( ntk.size(), 0 );
  uint32_t n = ntk.num_pis();
  ntk.foreach_pi( [&]( auto const& node, auto i ) { idx[ntk.node_to_index( node )] = i + 1; } );
  std::vector<std::string> lines;
  uint32_t next = n + 1;
  auto lit = [&]( typename Ntk::signal const& f ) {
    return 2 * idx[ntk.node_to_index( ntk.get_node( f ) )] + ( ntk.is_complemented( f ) ? 1 : 0 );
  };
  ntk.foreach_gate( [&]( auto const& node ) {
    std::vector<uint32_t> fi;
    ntk.foreach_fanin( node, [&]( auto const& f ) { fi.push_back( lit( f ) ); } );
    bool x = false;
    if constexpr ( std::is_same_v<Ntk, xag_network> )
      x = ntk.is_xor( node );
    lines.push_back( std::string( x ? "X " : "A " ) + std::to_string( fi[0] ) + " " + std::to_string( fi[1] ) );
    idx[ntk.node_to_index( node )] = next++;
  } );
  std::ofstream out( path );
  out << n << " " << lines.size() << " " << ntk.num_pos() << "\n";
  for ( auto& l : lines )
    out << l << "\n";
  ntk.foreach_po( [&]( auto const& f ) { out << lit( f ) << "\n"; } );
}

template<class Ntk>
struct Opt
{
  using db_t = std::conditional_t<std::is_same_v<Ntk, xag_network>,
                                  xag_npn_resynthesis<Ntk, xag_network, xag_npn_db_kind::xag_complete>,
                                  xag_npn_resynthesis<Ntk, xag_network, xag_npn_db_kind::aig_complete>>;
  db_t resyn;
  exact_library<Ntk> lib;
  std::mt19937 rnd;
  Opt( uint32_t seed ) : lib( resyn ), rnd( seed ) {}

  void do_rewrite( Ntk& ntk, bool zero )
  {
    rewrite_params ps;
    ps.allow_zero_gain = zero;
    ps.use_dont_cares = rnd() % 2;
    rewrite( ntk, lib, ps );
    ntk = cleanup_dangling( ntk );
  }
  void do_resub( Ntk& ntk )
  {
    resubstitution_params ps;
    ps.max_pis = 6 + rnd() % 7;
    ps.max_inserts = 1 + rnd() % 3;
    ps.max_divisors = 150;
    depth_view dv{ ntk };
    fanout_view fv{ dv };
    if constexpr ( std::is_same_v<Ntk, xag_network> )
      xag_resubstitution( fv, ps );
    else
      aig_resubstitution( fv, ps );
    ntk = cleanup_dangling( ntk );
  }
  void do_simresub( Ntk& ntk )
  {
    resubstitution_params ps;
    ps.max_pis = 8 + rnd() % 8;
    ps.max_inserts = 1 + rnd() % 3;
    ps.max_divisors = 200;
    ps.odc_levels = rnd() % 3;
    sim_resubstitution( ntk, ps );
    ntk = cleanup_dangling( ntk );
  }
  void do_fraig( Ntk& ntk )
  {
    functional_reduction( ntk );
    ntk = cleanup_dangling( ntk );
  }
  void do_lutremap( Ntk& ntk )
  {
    uint32_t K = 3 + rnd() % 4;
    lut_map_params ps;
    ps.cut_enumeration_ps.cut_size = K;
    ps.cut_enumeration_ps.cut_limit = 8;
    ps.area_oriented_mapping = rnd() % 2;
    mapping_view<Ntk, true> mv{ ntk };
    lut_map<decltype( mv ), true>( mv, ps );
    const auto kl = *collapse_mapped_network<klut_network>( mv );
    if ( K <= 4 )
      ntk = node_resynthesis<Ntk>( kl, resyn );
    else
    {
      sop_factoring<Ntk> sf;
      ntk = node_resynthesis<Ntk>( kl, sf );
    }
    ntk = cleanup_dangling( ntk );
  }
  void do_balance( Ntk& ntk )
  {
    if constexpr ( std::is_same_v<Ntk, xag_network> )
      xag_balance( ntk );
    else
      aig_balance( ntk );
    ntk = cleanup_dangling( ntk );
  }
  void compress( Ntk& ntk )
  {
    for ( int j = 0; j < 4; ++j )
    {
      switch ( rnd() % 4 )
      {
      case 0: do_rewrite( ntk, false ); break;
      case 1: do_resub( ntk ); break;
      case 2: do_simresub( ntk ); break;
      case 3: do_rewrite( ntk, false ); do_resub( ntk ); break;
      }
    }
  }
  void decompress( Ntk& ntk )
  {
    switch ( rnd() % 4 )
    {
    case 0: case 1: do_lutremap( ntk ); break;
    case 2: do_rewrite( ntk, true ); break;
    case 3: do_balance( ntk ); do_rewrite( ntk, true ); break;
    }
  }
};

template<class Ntk>
int run( const char* in, const char* out, double T, uint32_t seed )
{
  Ntk orig = read_txt<Ntk>( in );
  Opt<Ntk> opt( seed );
  auto t0 = std::chrono::steady_clock::now();
  auto el = [&]() { return std::chrono::duration<double>( std::chrono::steady_clock::now() - t0 ).count(); };
  Ntk best = cleanup_dangling( orig );
  uint32_t init = best.num_gates();
  std::cerr << "init " << init << "\n";
  Ntk cur = best.clone();
  opt.compress( cur );
  uint32_t step = 0, last = 0;
  uint32_t slack = getenv( "MTX_SLACK" ) ? atoi( getenv( "MTX_SLACK" ) ) : 2;
  while ( el() < T )
  {
    ++step;
    Ntk nxt = cur.clone();
    opt.decompress( nxt );
    opt.compress( nxt );
    if ( nxt.num_gates() < best.num_gates() )
    {
      best = nxt.clone();
      last = step;
      std::cerr << "step " << step << " t=" << el() << " best " << best.num_gates() << "\n";
      write_txt( best, out );
    }
    // accept: walk with slack
    if ( nxt.num_gates() <= best.num_gates() + slack + ( opt.rnd() % 3 ) )
      cur = nxt;
    else if ( step - last > 30 && opt.rnd() % 4 == 0 )
      cur = best.clone();
  }
  if ( getenv( "MTX_ALT" ) && best.num_gates() >= init )
    best = cleanup_dangling( cur );
  auto m = miter<Ntk>( orig, best );
  if ( !m || !*equivalence_checking( *m ) )
  {
    std::cerr << "NOT EQUIVALENT\n";
    return 2;
  }
  std::cerr << "final " << best.num_gates() << " steps " << step << "\n";
  write_txt( best, out );
  return 0;
}

int main( int argc, char** argv )
{
  if ( argc < 6 )
    return 1;
  std::string mode = argv[1];
  if ( mode == "xag" )
    return run<xag_network>( argv[2], argv[3], atof( argv[4] ), atoi( argv[5] ) );
  return run<aig_network>( argv[2], argv[3], atof( argv[4] ), atoi( argv[5] ) );
}
