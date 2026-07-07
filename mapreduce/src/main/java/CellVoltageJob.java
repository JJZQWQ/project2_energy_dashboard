import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class CellVoltageJob {
    public static class CellVoltageMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(record.maxCellVoltage + "," + record.minCellVoltage);
            context.write(outKey, outValue);
        }
    }

    public static class CellVoltageReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double maxSum = 0;
            double minSum = 0;
            int count = 0;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                maxSum += Double.parseDouble(parts[0]);
                minSum += Double.parseDouble(parts[1]);
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(maxSum / count) + "\t" + CsvUtils.format2(minSum / count) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("CellVoltageJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "cell voltage statistics");
        job.setJarByClass(CellVoltageJob.class);
        job.setMapperClass(CellVoltageMapper.class);
        job.setReducerClass(CellVoltageReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_cell_voltage", "record_hour", "avg_max_cell_voltage", "avg_min_cell_voltage", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

