// Event simulation of the frozen UP5K UART placements. Input format is checked
// by capture_dec28_sdf.py. Time is in integer ps relative to each rising edge.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <queue>
#include <stdexcept>
#include <string>
#include <vector>

using namespace std;
constexpr int half = 41667;
constexpr int period = 2 * half;
constexpr int guard = 10000;
constexpr int bit_cycles = 104;
constexpr int clocks_per_request = 40710;
constexpr int reg_clock = 1747 + 1589 + 927;
constexpr int reg_output = reg_clock + 1390;

struct Link {
    int target, pin, delay;
};
struct Net {
    vector<Link> loads;
    int changes = 0, settled = 0, last_cycle = -1;
    bool value = false, before = false, target = false;
    int gate_version = 0;
};
struct Cell {
    int lut, flags, out, carry;
    array<int, 8> delays{};
    array<int, 8> versions{};
    int bits = 64;
    bool queued = false;
    bool registered() const { return flags & 1; }
    bool value() const { return (lut >> (bits & 15)) & 1; }
    bool carry_value() const {
        bool a = bits & 2, b = bits & 4;
        bool cin = flags & 4 ? flags & 8 : bits & 16;
        return (a && b) || (cin && (a || b));
    }
};
struct Event {
    int time, target, pin;
    bool value;
    int version = 0;
    bool operator<(const Event& e) const { return time > e.time; }
};

class Circuit {
    vector<Net> nets;
    vector<Cell> cells;
    vector<int> active, touched;
    priority_queue<Event> pending;
    int cycle = -1, max_offset = 0;
    int rx, reset, clk, global_clk;
    bool tx_value = true;
    int tx_changes = 0;
    void queue_reg(int id) {
        if (!cells[id].queued) {
            active.push_back(id);
            cells[id].queued = true;
        }
    }
    void drive(int id, bool value, int time) {
        auto& net = nets[id];
        if (net.value == value) return;
        if (cycle >= 0) {
            if (time > period - guard) throw runtime_error("Late event");
            max_offset = max(max_offset, time);
            if (net.last_cycle != cycle) {
                net.last_cycle = cycle;
                net.before = net.value;
                touched.push_back(id);
            }
            ++net.changes;
        }
        net.value = value;
        for (const auto& link : net.loads) {
            int version = link.pin < 0 ? 0 : ++cells[link.target].versions[link.pin];
            pending.push({time + link.delay, link.target, link.pin, value, version});
        }
    }
    void schedule(int net_id, bool value, int time) {
        auto& net = nets[net_id];
        if (net.target == value) return;
        net.target = value;
        ++net.gate_version;
        if (value != net.value) pending.push({time, net_id, -1, value, net.gate_version});
    }
    void settle() {
        while (!pending.empty()) {
            auto e = pending.top();
            pending.pop();
            if (e.time >= period - 1) throw runtime_error("Event beyond sampling boundary");
            if (e.pin == -1) {
                if (e.version == 0 || e.version == nets[e.target].gate_version)
                    drive(e.target, e.value, e.time);
                continue;
            }
            if (e.pin == -2) {
                if (cycle >= 0 && tx_value != e.value) ++tx_changes;
                tx_value = e.value;
                continue;
            }
            auto& cell = cells[e.target];
            if (e.version != cell.versions[e.pin]) continue;
            int mask = 1 << e.pin;
            if (bool(cell.bits & mask) == e.value) continue;
            cell.bits ^= mask;
            if (cell.registered()) queue_reg(e.target);
            if (cell.carry >= 0 && (e.pin == 1 || e.pin == 2 || e.pin == 4)) {
                int delay = cell.delays[e.pin == 4 ? 6 : e.pin + 3];
                if (delay) schedule(cell.carry, cell.carry_value(), e.time + delay);
            }
            if (cell.out >= 0 && !cell.registered() && e.pin < 4 && cell.delays[e.pin]) {
                schedule(cell.out, cell.value(), e.time + cell.delays[e.pin]);
            }
        }
        for (int id : touched) nets[id].settled += nets[id].value != nets[id].before;
        touched.clear();
    }
public:
    explicit Circuit(istream& input) {
        int net_count, cell_count, link_count;
        input >> net_count >> cell_count >> link_count >> rx >> reset >> clk >> global_clk;
        nets.resize(net_count);
        cells.resize(cell_count);
        for (int id = 0; id < cell_count; ++id) {
            auto& c = cells[id];
            input >> c.lut >> c.flags >> c.out >> c.carry;
            for (int& delay : c.delays) input >> delay;
            if (c.registered()) queue_reg(id);
        }
        for (int i = 0; i < link_count; ++i) {
            int id;
            Link link;
            input >> id >> link.target >> link.pin >> link.delay;
            nets.at(id).loads.push_back(link);
            if (link.pin == 6) cells[link.target].bits &= ~64;
        }
        if (!input) throw runtime_error("Invalid netlist");
        for (auto& cell : cells) {
            if (cell.carry >= 0) drive(cell.carry, cell.carry_value(), 0);
            if (cell.out >= 0 && !cell.registered()) drive(cell.out, cell.value(), 0);
        }
        for (auto& net : nets) net.target = net.value;
        drive(rx, true, 1);
        settle();
        for (int i = 0; i < 424; ++i) {
            if (i == 8) drive(reset, true, 0);
            tick(true);
        }
        if (!tx_value) throw runtime_error("TX failed to idle");
        cycle = 0;
    }
    bool tick(bool rx_value) {
        // The clock tree is uniform. A register with unchanged data, reset
        // and enable cannot change again until an input changes.
        for (int id : active) {
            auto& c = cells[id];
            c.queued = false;
            if (c.bits & 64) {
                bool value = c.bits & 128 ? c.flags & 2 : c.value();
                if (value != nets[c.out].value) pending.push({reg_output, c.out, -1, value});
            }
        }
        active.clear();
        drive(rx, rx_value, half);
        settle();
        if (cycle >= 0) ++cycle;
        return tx_value;
    }
    void report(ostream& out, int replies) {
        cout << "TX transitions " << tx_changes << "\n";
        out << "# samples " << cycle << " max_offset_ps " << max_offset
            << " late_events 0 replies " << replies << '\n';
        for (int id = 0; id < int(nets.size()); ++id) {
            const auto& net = nets[id];
            bool clock = id == clk || id == global_clk;
            out << id << ' ' << (clock ? 2 * cycle : net.changes)
                << " 0 " << net.settled << " 0\n";
        }
    }
};

int main() {
    ifstream design("design.txt"), frames("frames.txt");
    Circuit circuit(design);
    int n;
    if (!(frames >> n) || n <= 0) throw runtime_error("Invalid workload");
    for (int image = 0; image < n; ++image) {
        array<int, 26> request;
        array<int, 13> expected;
        for (int& byte : request) frames >> byte;
        for (int& byte : expected) frames >> byte;
        if (!frames) throw runtime_error("Missing frame");
        int byte_index = 0, sample = -1, bit = 0, reply = 0;
        bool previous = true;
        for (int tick = 0; tick < clocks_per_request; ++tick) {
            int index = tick / 1041;
            int phase = tick % 1041;
            bool rx = true;
            if (index < 26 && phase > 0) {
                int position = (phase - 1) / bit_cycles;
                rx = position == 9 || (position > 0 && (request[index] >> (position - 1) & 1));
            }
            bool tx = circuit.tick(rx);
            if (previous && !tx && sample < 0) {
                if (tick != 27023 + byte_index * 1041) throw runtime_error("Unexpected UART start cycle");
                if (byte_index >= 13) throw runtime_error("Extra reply");
                sample = tick + 156;
                bit = 0;
                reply = 0;
            }
            previous = tx;
            if (tick == sample) {
                if (bit < 8) {
                    reply |= int(tx) << bit++;
                    sample += bit_cycles;
                } else {
                    if (!tx || reply != expected[byte_index++]) throw runtime_error("Reply mismatch");
                    sample = -1;
                }
            }
        }
        if (byte_index != 13 || sample != -1 || !previous) {
            ofstream diagnostic("partial.txt");
            circuit.report(diagnostic, image);
            diagnostic.close();
            cerr << "image " << image << " bytes " << byte_index << " next sample " << sample << " TX " << previous << endl;
            throw runtime_error("Incomplete reply");
        }
    }
    ofstream output("counts.txt");
    circuit.report(output, n);
    cout << "PASS: " << n << "/" << n << " UART replies bit-exact (scores + class)\n";
}
