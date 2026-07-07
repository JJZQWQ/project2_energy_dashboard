import java.io.IOException;
import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.Mapper;
import org.apache.hadoop.mapreduce.Reducer;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;

public class SocTemperatureVarianceJob {
    public static class VarianceMapper extends Mapper<Object, Text, Text, Text> {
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

    public static class VarianceReducer extends Reducer<Text, Text, Text, Text> {
        private final Text outValue = new Text();

        @Override
        protected void reduce(Text key, Iterable<Text> values, Context context) throws IOException, InterruptedException {
            double maxSum = 0;
            double minSum = 0;
            double maxSquareSum = 0;
            double minSquareSum = 0;
            int count = 0;
            for (Text value : values) {
                String[] parts = value.toString().split(",");
                if (parts.length != 2) {
                    continue;
                }
                double maxTemperature = Double.parseDouble(parts[0]);
                double minTemperature = Double.parseDouble(parts[1]);
                maxSum += maxTemperature;
                minSum += minTemperature;
                maxSquareSum += maxTemperature * maxTemperature;
                minSquareSum += minTemperature * minTemperature;
                count++;
            }
            if (count > 0) {
                double avgMax = maxSum / count;
                double avgMin = minSum / count;
                double maxVariance = maxSquareSum / count - avgMax * avgMax;
                double minVariance = minSquareSum / count - avgMin * avgMin;
                outValue.set(CsvUtils.format2(avgMax) + "\t" + CsvUtils.format2(avgMin) + "\t"
                    + CsvUtils.format2(maxVariance) + "\t" + CsvUtils.format2(minVariance) + "\t" + count);
                context.write(key, outValue);
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (!JobOutputs.isValidArgs(args)) {
            System.err.println(JobOutputs.usage("SocTemperatureVarianceJob"));
            System.exit(2);
        }
        Job job = Job.getInstance(new Configuration(), "soc temperature variance statistics");
        job.setJarByClass(SocTemperatureVarianceJob.class);
        job.setMapperClass(VarianceMapper.class);
        job.setReducerClass(VarianceReducer.class);
        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(Text.class);
        FileInputFormat.addInputPath(job, new Path(args[0]));
        JobOutputs.configure(job, args, "t_soc_temperature_variance", "soc_segment", "avg_max_temperature", "avg_min_temperature", "max_temperature_variance", "min_temperature_variance", "record_count");
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}

