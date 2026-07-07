import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class TemperatureTrendJob {
    public static class TemperatureMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(record.hour);
            outValue.set(record.maxTemperature + "," + record.minTemperature);
            context.write(outKey, outValue);
        }
    }

    public static class TemperatureReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double maxTemperature = Double.NEGATIVE_INFINITY;
            double minTemperature = Double.POSITIVE_INFINITY;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                maxTemperature = Math.max(maxTemperature, Double.parseDouble(parts[0]));
                minTemperature = Math.min(minTemperature, Double.parseDouble(parts[1]));
            }
            if (maxTemperature > Double.NEGATIVE_INFINITY && minTemperature < Double.POSITIVE_INFINITY) {
                outValue.set(CsvUtils.format2(maxTemperature) + "\t" + CsvUtils.format2(minTemperature));
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("TemperatureTrendJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "temperature trend statistics");
        job.setJarByClass(TemperatureTrendJob.class);
        job.setMapperClass(TemperatureMapper.class);
        job.setReducerClass(TemperatureReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_temperature_trend", "record_hour", "max_temperature", "min_temperature");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

