import matplotlib.pyplot as plt


def plot_results(
    results,
):

    x = [
        r[0]
        for r in results
    ]

    y = [
        r[1]
        for r in results
    ]

    plt.figure(
        figsize=(10, 6)
    )

    plt.plot(
        x,
        y,
        marker="o",
    )

    plt.xlabel(
        "Applications Submitted"
    )

    plt.ylabel(
        "Match Probability"
    )

    plt.title(
        "Medical Physics Residency Match Simulation"
    )

    plt.grid()

    plt.tight_layout()

    plt.savefig(
        "data/outputs/plots/"
        "strength_sensitivity.png",
        dpi=300,
    )

    plt.show()

def plot_multiple_results(
    results_dict,
):

    plt.figure(
        figsize=(10, 6)
    )

    for label, results in results_dict.items():

        x = [r[0] for r in results]

        y = [r[1] for r in results]

        plt.plot(
            x,
            y,
            marker="o",
            label=label,
        )

    plt.xlabel(
        "Applications Submitted"
    )

    plt.ylabel(
        "Match Probability"
    )

    plt.title(
        "Match Probability vs Applications"
    )

    plt.legend()

    plt.grid(True)

    plt.tight_layout()

    plt.savefig(
        "data/outputs/plots/"
        "strength_sensitivity.png",
        dpi=300,
    )

    plt.show()