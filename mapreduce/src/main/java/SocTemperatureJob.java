import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class SocTemperatureJob {
    public static class SocTemperatureMapper extends Mapper<Object, Text, Text, Text> {
        private final Text outKey = new Text();
        private final Text outValue = new Text();

        @Override
        protected void map(Object key, Text value, Context context) throws IOException, InterruptedException {
            CsvUtils.BatteryRecord record = CsvUtils.parseBattery(value.toString());
            if (record == null) {
                return;
            }
            outKey.set(CsvUtils.socSegment(record.soc));
            outValue.set(record.maxTemperature + "," + record.minTemperature);
            context.write(outKey, outValue);
        }
    }

    public static class SocTemperatureReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double maxTemperatureSum = 0;
            double minTemperatureSum = 0;
            int count = 0;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                maxTemperatureSum += Double.parseDouble(parts[0]);
                minTemperatureSum += Double.parseDouble(parts[1]);
                count++;
            }
            if (count > 0) {
                outValue.set(CsvUtils.format2(maxTemperatureSum / count) + "\t"
                    + CsvUtils.format2(minTemperatureSum / count) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("SocTemperatureJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "soc temperature statistics");
        job.setJarByClass(SocTemperatureJob.class);
        job.setMapperClass(SocTemperatureMapper.class);
        job.setReducerClass(SocTemperatureReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_soc_temperature", "soc_segment", "avg_max_temperature", "avg_min_temperature", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

