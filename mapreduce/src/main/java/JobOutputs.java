import java.sql.SQLException;
import java.util.Arrays;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;

public final class JobOutputs {
    private JobOutputs() {
    }

    public static boolean isValidArgs(String[] args) {
        return args.length == 2 || (args.length >= 5 && "--mysql".equals(args[1]));
    }

    public static String usage(String jobName) {
        return "Usage:\n"
            + "  " + jobName + " <input> <hdfs-output>\n"
            + "  " + jobName + " <input> --mysql <jdbc-url> <user> <password> [--no-truncate]\n"
            + "Example:\n"
            + "  " + jobName + " /Car/dsv13r1.csv --mysql "
            + "jdbc:mysql://192.168.26.130:3306/energy_project2?useSSL=false\\&serverTimezone=Asia/Shanghai "
            + "energy 123456";
    }

    public static void configure(Job job, String[] args, String table, String... columns) throws Exception {
        if (args.length == 2) {
            FileOutputFormat.setOutputPath(job, new Path(args[1]));
            return;
        }
        String jdbcUrl = args[2];
        String user = args[3];
        String password = args[4];
        boolean truncate = Arrays.stream(args).noneMatch("--no-truncate"::equals);
        MySqlOutputFormat.configure(job.getConfiguration(), jdbcUrl, user, password, table, columns);
        if (truncate) {
            truncateTable(jdbcUrl, user, password, table);
        }
        job.setOutputFormatClass(MySqlOutputFormat.class);
    }

    private static void truncateTable(String jdbcUrl, String user, String password, String table) throws SQLException {
        MySqlOutputFormat.truncateTable(jdbcUrl, user, password, table);
    }
}
