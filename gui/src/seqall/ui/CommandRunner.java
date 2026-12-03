package seqall.ui;

import javax.swing.SwingWorker;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.List;
import java.util.function.Consumer;

public class CommandRunner extends SwingWorker<Void, String> {
    private final List<String> command;
    private Process process;
    private final Consumer<String> onLine;
    private final Consumer<Boolean> onFinish;

    public CommandRunner(List<String> command, Consumer<String> onLine, Consumer<Boolean> onFinish) {
        this.command = command;
        this.onLine = onLine;
        this.onFinish = onFinish;
    }

    @Override
    protected Void doInBackground() throws Exception {
        try {
            ProcessBuilder pb = new ProcessBuilder(command);
            pb.redirectErrorStream(true);
            process = pb.start();
            try (BufferedReader br = new BufferedReader(new InputStreamReader(process.getInputStream()))) {
                String line;
                while ((line = br.readLine()) != null) {
                    publish(line);
                }
            }
            int code = process.waitFor();
            publish(">>> exit code: " + code);
            if (onFinish != null) onFinish.accept(code == 0);
        } catch (Exception e) {
            publish(">>> ERROR: " + e.getMessage());
            if (onFinish != null) onFinish.accept(false);
        }
        return null;
    }

    @Override
    protected void process(List<String> chunks) {
        if (onLine == null) return;
        for (String s : chunks) onLine.accept(s);
    }

    public void stop() {
        if (process != null) process.destroyForcibly();
    }
}