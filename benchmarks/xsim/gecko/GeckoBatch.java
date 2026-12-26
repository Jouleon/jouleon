import ch.technokrat.gecko.GeckoExternal;
import ch.technokrat.gecko.GeckoSim;
import ch.technokrat.gecko.geckocircuits.datacontainer.DataJunkCompressable;
import java.awt.Component;
import java.awt.Container;
import java.awt.Dialog;
import java.awt.Window;
import java.io.BufferedWriter;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Locale;
import javax.swing.JOptionPane;

/**
 * Batch driver for GeckoCIRCUITS, which has no command-line mode of its own: opens one circuit file,
 * simulates it and writes the recorded signals, all through the program's scripting interface
 * (GeckoExternal, the methods of GeckoSCRIPT).
 *
 * <pre>java -cp gecko.jar:. GeckoBatch circuit.ipes out.txt SIGNAL[,SIGNAL...] STEPS RUNS</pre>
 *
 * STEPS is the number of time steps (step length from the circuit file), RUNS how often the same
 * simulation is repeated in this process. out.txt gets one line per time step of the last run:
 * the time label of the program in s, then the signals (V, A). Standard output gets one line
 * "solve_s VALUE" per run: the wall time of the time-step loop alone in s.
 */
public final class GeckoBatch {
    private GeckoBatch() { }

    public static void main(final String[] args) {
        int status = 1;
        final Thread watch = new Thread(GeckoBatch::stopOnDialog);
        watch.setDaemon(true);
        watch.start();
        try {
            run(args[0], args[1], args[2].split(","), Integer.parseInt(args[3]), Integer.parseInt(args[4]));
            status = 0;
        } catch (Throwable error) {
            error.printStackTrace();
        }
        System.out.flush();
        System.err.flush();
        // The program window keeps its threads alive: end the process without waiting for them.
        Runtime.getRuntime().halt(status);
    }

    /** The program reports errors in message boxes nobody can close here: print the text and stop. */
    private static void stopOnDialog() {
        while (true) {
            for (final Window window : Window.getWindows()) {
                if (window instanceof Dialog && window.isShowing()) {
                    System.err.println("Error: GeckoCIRCUITS shows the dialog \"" + ((Dialog) window).getTitle() + "\": "
                            + message(window));
                    System.err.flush();
                    Runtime.getRuntime().halt(2);
                }
            }
            try {
                Thread.sleep(200);
            } catch (InterruptedException e) {
                return;
            }
        }
    }

    private static String message(final Container container) {
        for (final Component child : container.getComponents()) {
            if (child instanceof JOptionPane) {
                return String.valueOf(((JOptionPane) child).getMessage());
            }
            if (child instanceof Container) {
                final String text = message((Container) child);
                if (!text.isEmpty()) {
                    return text;
                }
            }
        }
        return "";
    }

    private static void run(final String circuit, final String output, final String[] signals, final int steps,
            final int runs) throws Exception {
        GeckoSim._isTestingMode = true; // no restart in a second JVM, no last-used file
        GeckoSim._initialShow = false;
        GeckoSim.main(new String[0]);
        // Keep every bit of the recorded (single precision) values: the default drops the last nine.
        DataJunkCompressable.setPrecisionField(-1);
        GeckoExternal.openFile(circuit);
        for (int k = 0; k < runs; k++) {
            GeckoExternal.initSimulation();
            final long start = System.nanoTime();
            GeckoExternal.simulateSteps(steps);
            final double seconds = (System.nanoTime() - start) * 1e-9;
            GeckoExternal.endSimulation();
            System.out.println(String.format(Locale.ROOT, "solve_s %.9f", seconds));
        }
        final double tEnd = GeckoExternal.get_Tend();
        final double[] time = GeckoExternal.getTimeArray(signals[0], 0.0, tEnd, 1);
        final float[][] data = new float[signals.length][];
        for (int i = 0; i < signals.length; i++) {
            data[i] = GeckoExternal.getSignalData(signals[i], 0.0, tEnd, 1);
            if (data[i].length != time.length || time.length == 0) {
                throw new IllegalStateException("no data for signal " + signals[i]);
            }
        }
        try (PrintWriter out = new PrintWriter(new BufferedWriter(Files.newBufferedWriter(Paths.get(output))))) {
            for (int k = 0; k < time.length; k++) {
                final StringBuilder line = new StringBuilder().append(time[k]);
                for (final float[] column : data) {
                    line.append(' ').append(column[k]);
                }
                out.println(line);
            }
        }
    }
}
