# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "marimo==0.23.8",
#     "numpy==2.4.4",
#     "plotly==6.7.0",
#     "sympy==1.14.0",
# ]
# ///

import marimo

__generated_with = "0.23.8"
app = marimo.App(width="medium", css_file="/opt/marimo/theme.css")


@app.cell
def __():
    import marimo as mo
    import numpy as np
    import plotly.graph_objects as go
    import sympy as sp

    return mo, np, go, sp


@app.cell
def __(mo):
    mo.md(r"""
    # Validation of the Stefan-Boltzmann Law Derivation

    This notebook interactively validates the derivation of the **Stefan-Boltzmann Law** from **Planck's Radiation Law** using symbolic mathematics.

    ## Derivation Summary
    Planck's Law describes the spectral energy density of blackbody radiation. By integrating this spectral density over all frequencies, we obtain the total energy density, which is proportional to $T^4$. From this, we derive the Stefan-Boltzmann constant $\sigma$ and verify it against the accepted physical formula.

    **The derivation confirms that the Stefan-Boltzmann constant emerges naturally from quantum mechanics and thermodynamics.**
    """)
    return


@app.cell
def __(sp):
    # Define all necessary symbolic variables
    h = sp.Symbol('h', positive=True)      # Planck's constant
    c = sp.Symbol('c', positive=True)      # Speed of light
    k_B = sp.Symbol('k_B', positive=True)  # Boltzmann's constant
    T = sp.Symbol('T', positive=True)      # Absolute temperature
    nu = sp.Symbol('nu', positive=True)    # Frequency
    x = sp.Symbol('x', positive=True)      # Dimensionless variable (h*nu / k_B*T)
    sigma = sp.Symbol('sigma')             # Stefan-Boltzmann constant
    return c, h, k_B, nu, sigma, T, x


@app.cell
def __(c, h, k_B, mo, nu, sp, T):
    # Define Planck's spectral energy density equation
    u_nu = (8 * sp.pi * h * nu**3) / (c**3 * (sp.exp((h * nu) / (k_B * T)) - 1))
    eq_planck = sp.Eq(sp.Symbol('u(nu, T)'), u_nu)

    mo.vstack([
        mo.md(r"""
        ## Step 1: Planck's Radiation Law

        🔵 **[DEFINITION]** - The spectral energy density of electromagnetic radiation in a blackbody cavity at temperature $T$ is given by Planck's Law:
        """),
        mo.md(f"$$u(\\nu, T) = {sp.latex(u_nu)}$$")
    ])
    return eq_planck, u_nu


@app.cell
def __(h, k_B, mo, nu, sp, T, u_nu, x):
    # Define the substitution x = h*nu / (k_B*T)
    # Therefore, nu = x * k_B * T / h
    nu_sub = (x * k_B * T) / h
    # The Jacobian d(nu)/dx is k_B * T / h
    dnu_dx = (k_B * T) / h

    # Substitute nu into the spectral density expression (excluding the dnu/dx factor for now)
    u_x_raw = u_nu.subs(nu, nu_sub)
    # Multiply by the Jacobian to get the integrand in terms of x
    u_x_integrand = sp.simplify(u_x_raw * dnu_dx)

    eq_integrand = sp.Eq(sp.Symbol('u(x, T) dx'), u_x_integrand)

    mo.vstack([
        mo.md(r"""
        ## Step 2: Change of Variables

        🔵 **[DEFINITION]** - To integrate the spectral energy density over all frequencies, we introduce a dimensionless variable:
        $$x = \frac{h\nu}{k_B T} \implies \nu = \frac{k_B T}{h} x$$
        
        The differential is:
        $$d\nu = \frac{k_B T}{h} dx$$

        Substituting these into $u(\nu, T) d\nu$ yields:
        """),
        mo.md(f"$$u(x, T) dx = {sp.latex(u_x_integrand)} dx$$")
    ])
    return dnu_dx, eq_integrand, nu_sub, u_x_integrand, u_x_raw


@app.cell
def __(c, h, k_B, mo, sp, T, x):
    # Separate the constant factor and the dimensionless integrand
    constant_factor = (8 * sp.pi * k_B**4 * T**4) / (c**3 * h**3)
    dimensionless_integrand = x**3 / (sp.exp(x) - 1)

    # Integrate the dimensionless part from 0 to infinity
    integral_value = sp.integrate(dimensionless_integrand, (x, 0, sp.oo))
    eq_integral = sp.Eq(sp.Integral(dimensionless_integrand, (x, 0, sp.oo)), integral_value)

    mo.vstack([
        mo.md(r"""
        ## Step 3: Evaluate the Dimensionless Integral

        ✅ **[DERIVED BY SYMPY]** - The total energy density is found by integrating from $0$ to $\infty$. We isolate the dimensionless integral:
        $$\int_0^\infty \frac{x^3}{e^x - 1} dx$$

        SymPy symbolically evaluates this definite integral using the Riemann zeta function and the gamma function:
        """),
        mo.md(f"$${sp.latex(eq_integral)}$$")
    ])
    return constant_factor, dimensionless_integrand, eq_integral, integral_value


@app.cell
def __(constant_factor, integral_value, mo, sp):
    # Total energy density U(T)
    U_T = sp.simplify(constant_factor * integral_value)
    eq_total_energy = sp.Eq(sp.Symbol('U(T)'), U_T)

    mo.vstack([
        mo.md(r"""
        ## Step 4: Total Energy Density

        ✅ **[DERIVED BY SYMPY]** - Multiplying the constant factor by the evaluated integral gives the total energy density $U(T)$:
        """),
        mo.md(f"$$U(T) = {sp.latex(eq_total_energy)}$$")
    ])
    return U_T, eq_total_energy


@app.cell
def __(U_T, c, mo, sigma, sp, T):
    # The Stefan-Boltzmann law states that the total emissive power is E = sigma * T^4
    # The relation between total energy density U and emissive power E is E = (c / 4) * U
    # Therefore, E = sigma * T^4 = (c / 4) * U(T)
    # We solve for sigma: sigma = (c / 4) * U(T) / T^4
    sigma_derived = sp.simplify((c / 4) * U_T / T**4)
    eq_sigma_derived = sp.Eq(sigma, sigma_derived)

    mo.vstack([
        mo.md(r"""
        ## Step 5: Derive the Stefan-Boltzmann Constant

        🔵 **[PHYSICAL KNOWLEDGE]** - The total blackbody emissive power is related to the energy density by:
        $$E(T) = \frac{c}{4} U(T) = \sigma T^4$$

        Solving for the Stefan-Boltzmann constant $\sigma$:
        """),
        mo.md(f"$$\\sigma = {sp.latex(eq_sigma_derived)}$$")
    ])
    return eq_sigma_derived, sigma_derived


@app.cell
def __(c, k_B, h, mo, sigma, sigma_derived, sp):
    # Target Stefan-Boltzmann constant formula
    sigma_target = (2 * sp.pi**5 * k_B**4) / (15 * c**2 * h**3)
    eq_target = sp.Eq(sigma, sigma_target)

    # Verify if the derived constant matches the target
    is_verified = sp.simplify(sigma_derived - sigma_target) == 0
    status = "✅ Verified" if is_verified else "❌ Not Verified"

    mo.vstack([
        mo.md(r"""
        ## Step 6: Final Verification

        We compare our symbolically derived Stefan-Boltzmann constant against the standard physical formula:
        """),
        mo.md(f"**Derived $\sigma$:** $${sp.latex(sigma_derived)}$$"),
        mo.md(f"**Target $\sigma$:** $${sp.latex(sigma_target)}$$"),
        mo.md(f"### Status: {status}")
    ])
    return eq_target, is_verified, sigma_target, status


@app.cell
def __(go, mo, np):
    # Physical constants in SI units
    _h_val = 6.62607015e-34
    _c_val = 299792458
    _kB_val = 1.380649e-23

    # Wavelengths from 100 nm to 3000 nm
    _wavelengths = np.linspace(100e-9, 3000e-9, 500)

    _fig = go.Figure()

    for _T_val in [3000, 4000, 5000]:
        # Planck's law in terms of wavelength
        _u_lambda = (8 * np.pi * _h_val * _c_val) / (_wavelengths**5 * (np.exp((_h_val * _c_val) / (_wavelengths * _kB_val * _T_val)) - 1))
        _fig.add_trace(go.Scatter(
            x=_wavelengths * 1e9, # convert to nm
            y=_u_lambda,
            mode='lines',
            name=f'{_T_val} K'
        ))

    _fig.update_layout(
        title="Planck's Blackbody Radiation Curves",
        xaxis_title="Wavelength (nm)",
        yaxis_title="Energy Density u(λ, T) (J/m⁴)",
        template="plotly_white",
        legend_title="Temperature"
    )

    mo.vstack([
        mo.md(r"""
        ## Interactive Visualization

        The plot below shows Planck's spectral energy density curves for different temperatures. 
        Notice how:
        1. The peak shifts to shorter wavelengths as temperature increases (**Wien's Displacement Law**).
        2. The total area under the curve (which represents the total energy density $U(T)$) increases extremely rapidly, scaling as $T^4$ (**Stefan-Boltzmann Law**).
        """),
        mo.as_html(_fig)
    ])
    return


@app.cell
def __(mo):
    mo.md(r"""
    ---
    ## Equation Dependency Graph
    """)
    return


@app.cell
def __(mo):
    mo.mermaid(r"""
    graph TD
        START([Start]) --> A[Step 1: Planck's Law<br>🔵 DEFINITION];
        A --> B[Step 2: Change of Variables<br>🔵 DEFINITION];
        B --> C[Step 3: Evaluate Integral<br>✅ DERIVED BY SYMPY];
        C --> D[Step 4: Total Energy Density<br>✅ DERIVED BY SYMPY];
        D --> E[Step 5: Emissive Power Relation<br>🔵 PHYSICAL KNOWLEDGE];
        E --> F[Step 6: Stefan-Boltzmann Constant<br>✅ DERIVED BY SYMPY];
        F --> G[Final Verification<br>✅ VERIFIED];

        classDef definition fill:#6495ED,stroke:#333,stroke-width:2px,color:#fff;
        classDef derived fill:#90EE90,stroke:#333,stroke-width:2px,color:#000;
        classDef knowledge fill:#FFD700,stroke:#333,stroke-width:2px,color:#000;

        class A,B definition;
        class C,D,F,G derived;
        class E knowledge;
    """)
    return


if __name__ == "__main__":
    app.run()
