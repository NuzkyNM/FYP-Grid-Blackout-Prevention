import pandapower as pp
import pandapower.networks as nw

def create_grid():
    # Load the standard IEEE 14-bus system
    # This is a pre-built grid often used for stability testing
    net = nw.case14()
    return net


if __name__ == "__main__":
    # 1. Create the grid
    my_grid = create_grid()

    # 2. Run a "Power Flow" calculation (simulate electricity)
    pp.runpp(my_grid)

    # 3. Print the results (Voltage at every bus)
    print("--- Simulation Successful! ---")
    print("Grid Buses (Nodes):")
    print(my_grid.bus)
    print("\nVoltages (p.u.):")
    print(my_grid.res_bus.vm_pu)